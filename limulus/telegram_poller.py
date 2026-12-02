import requests
import json
import logging
import time
from html import escape
from datetime import datetime
from pathlib import Path

from . import dashboard
from . import db_ops
from . import ods_ops

BASE_DIR = Path(__file__).resolve().parents[1]
SESSION_FILE = BASE_DIR / "session.json"
CHAT_ID = "6575275306"
DASHBOARD_OUTPUT = dashboard.DEFAULT_OUTPUT
LOGGER = logging.getLogger("limulus.telegram")
SEND_RETRY_DELAYS = (1, 2)
POLL_RETRY_INITIAL = 3
POLL_RETRY_MAX = 60
# Long polling: o Telegram segura a requisicao ate chegar uma atualizacao (ou
# ate o tempo limite) e responde na hora em que o botao e tocado.
POLL_TIMEOUT = 25
# Sessao HTTP unica reaproveita a conexao TLS com a API entre as chamadas,
# evitando um novo handshake a cada mensagem, edicao ou resposta de botao.
HTTP = requests.Session()


class TelegramTemporaryError(RuntimeError):
    pass


class TelegramConfigurationError(RuntimeError):
    pass


def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def read_token():
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return None
    with open(env_file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and line.split("=", 1)[0].upper() == "TELEGRAM_TOKEN":
                return line.split("=", 1)[1]
    return None


TOKEN = read_token()
API = f"https://api.telegram.org/bot{TOKEN}"


def send(text, reply_markup=None):
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    attempts = len(SEND_RETRY_DELAYS) + 1
    for attempt in range(1, attempts + 1):
        try:
            response = HTTP.post(
                f"{API}/sendMessage",
                json=payload,
                timeout=10,
            )
            if response.status_code in (401, 404):
                LOGGER.error("Falha permanente ao enviar mensagem: token invalido.")
                return False
            response.raise_for_status()
            return True
        except requests.RequestException as exc:
            if attempt >= attempts:
                LOGGER.error(
                    "Falha temporaria ao enviar mensagem tentativa=%s tipo=%s",
                    attempt,
                    type(exc).__name__,
                )
                return False
            delay = SEND_RETRY_DELAYS[attempt - 1]
            LOGGER.warning(
                "Falha temporaria ao enviar mensagem tentativa=%s tipo=%s espera=%ss",
                attempt,
                type(exc).__name__,
                delay,
            )
            time.sleep(delay)


def load_session():
    db_ops.init_db()
    session = None
    if SESSION_FILE.exists():
        try:
            with open(SESSION_FILE, encoding="utf-8") as f:
                session = json.load(f)
        except (OSError, json.JSONDecodeError):
            session = None

    if session:
        exercises = session.get("exercises", [])
        log_ids = [ex.get("log_id") for ex in exercises]
        if all(log_ids) and db_ops.is_session_incomplete(
            session.get("session_id"),
            log_ids,
        ):
            return session

    return ods_ops.recover_active_session()


def get_updates(offset=0):
    try:
        r = HTTP.get(
            f"{API}/getUpdates",
            params={"offset": offset, "timeout": POLL_TIMEOUT,
                    "allowed_updates": json.dumps(["message", "callback_query"])},
            timeout=POLL_TIMEOUT + 10,
        )
        if r.status_code in (401, 404):
            raise TelegramConfigurationError(
                "Token do Telegram invalido ou bot nao encontrado."
            )
        r.raise_for_status()
        payload = r.json()
        result = payload.get("result", [])
        if not isinstance(result, list):
            raise ValueError("Resposta sem lista de atualizacoes.")
        return result
    except TelegramConfigurationError:
        raise
    except (requests.RequestException, ValueError, json.JSONDecodeError) as exc:
        raise TelegramTemporaryError(type(exc).__name__) from None


def _command_name(text):
    normalized = text.strip().lower()
    if normalized.startswith("/"):
        return normalized.split(maxsplit=1)[0]
    return "registro_carga"


def _is_session_input(text):
    normalized = text.strip().lower()
    if normalized in {"/status", "/desfazer"}:
        return True
    try:
        float(normalized.replace(",", ".").split()[0])
        return True
    except (ValueError, IndexError):
        return False


def _format_weight(weight):
    if weight is None:
        return "-"
    return str(int(weight) if weight == int(weight) else weight).replace(".", ",")


def _format_body_weight(weight):
    return f"{float(weight):.1f}".replace(".", ",")


def _format_weight_date(recorded_at):
    return datetime.fromisoformat(recorded_at).strftime("%d/%m/%Y %H:%M")


def _display_exercise_name(name):
    return ods_ops.get_display_name(name)


def _format_current_exercise(ex):
    """Card do exercicio: barra, peso de cada set por lado da barra, reps e descanso."""
    name = ex["name"]
    weights = ods_ops.get_set_weights(name, ex.get("target_weight"), ex["sets"])
    lines = []
    for idx, weight in enumerate(weights, start=1):
        if name in ods_ops.LOAD_EQUIPMENT:
            side = _format_weight(ods_ops.weight_per_side(name, weight))
            lines.append(f"{idx} set  <b>{side} kg</b> em cada lado")
        else:
            lines.append(f"{idx} set  <b>{_format_weight(weight)} kg</b>")
    if not lines:
        lines.append(f"{ex['sets']} sets")
        lines.append("Envie o peso de cada lado e o RPE: <code>10 8</code>")
    bar = ods_ops.get_bar_label(name)
    return (
        f"<b>{escape(_display_exercise_name(name))}</b>\n"
        + (f"{escape(bar)}\n\n" if bar else "\n")
        + "\n".join(lines)
        + f"\n\n{ex['reps']} reps\n{ods_ops.get_rest_interval(name)} de descanso"
    )


def _format_training_msg(exercises):
    return "\n\n\n".join(_format_current_exercise(ex) for ex in exercises)


def _format_training_b_msg(exercises):
    lines = ["<b>Treino B</b>\n10 rodadas, 1 min de descanso"]
    for ex in exercises:
        line = f"<b>{escape(ex['name'])}</b>\n{ex['work']}"
        if ex.get("loading_note"):
            line += f"\n{ex['loading_note']}"
        lines.append(line)
    return "\n\n".join(lines)


def _format_exercises_msg(exercises):
    return "\n".join(
        f"{escape(_display_exercise_name(ex['name']))} {ex['sets']}x{ex['reps']}"
        for ex in exercises
    )


TECLADO_TREINO = "Iniciar treino"
TECLADO_DIETA = "Ver dieta"
# Rotulos do teclado anterior, que continua aberto no celular ate o bot enviar
# o teclado novo.
TECLADO_TREINO_ANTIGO = "⚔ Iniciar treino"
TECLADO_DIETA_ANTIGO = "🍖 Ver dieta"

KEYBOARD_START = {
    "keyboard": [[{"text": TECLADO_TREINO}, {"text": TECLADO_DIETA}]],
    "resize_keyboard": True,
    "is_persistent": True,
}


def telegram_action(method, payload):
    """Executa ações auxiliares sem expor URL ou token nos erros."""
    try:
        response = HTTP.post(f"{API}/{method}", json=payload, timeout=10)
        return response.status_code == 200 and response.json().get("ok", False)
    except (requests.RequestException, ValueError):
        LOGGER.warning("Falha na ação Telegram metodo=%s", method)
        return False


def _botoes_rpe(token):
    return {"inline_keyboard": [[
        {"text": str(rpe), "callback_data": f"rpe:{token}:{rpe}"}
        for rpe in (7, 8, 9, 10)
    ]]}


def send_current_exercise(ex):
    markup = None
    target = ex.get("target_weight")
    if target is not None and target > 0:
        markup = _botoes_rpe(db_ops.criar_botoes_rpe(ex["log_id"], target))
    send(_format_current_exercise(ex), reply_markup=markup)


def send_completion():
    send("Treino feito", reply_markup=KEYBOARD_START)


def handle_rpe_callback(query):
    message = query.get('message', {})
    if str(message.get('chat', {}).get('id', '')) != CHAT_ID or str(query.get('from', {}).get('id', '')) != CHAT_ID:
        return
    parts = query.get('data', '').split(':')
    if len(parts) != 3 or parts[0] != 'rpe' or parts[2] not in {'7', '8', '9', '10'}:
        telegram_action('answerCallbackQuery', {'callback_query_id': query['id'], 'text': 'Botão antigo.'})
        return
    session = load_session()
    result = db_ops.registrar_rpe_botao(parts[1], int(parts[2])) if session else None
    answer = {'callback_query_id': query['id']}
    if not result:
        answer['text'] = 'Botão antigo. Use /status.'
    telegram_action('answerCallbackQuery', answer)
    if not result:
        return
    ex = next(ex for ex in session['exercises'] if ex['log_id'] == result['log_id'])
    ex = dict(ex, target_weight=result['weight'])
    telegram_action('editMessageText', {
        'chat_id': CHAT_ID, 'message_id': message['message_id'], 'parse_mode': 'HTML',
        'text': f"{_format_current_exercise(ex)}\n\nRPE {parts[2]}",
        'reply_markup': {'inline_keyboard': []},
    })
    filled = db_ops.count_filled([ex['log_id'] for ex in session['exercises']])
    if filled == len(session['exercises']):
        send_completion()
    else:
        send_current_exercise(session['exercises'][filled])


def handle_generate():
    session = load_session()
    if session:
        filled = db_ops.count_filled([ex['log_id'] for ex in session['exercises']])
        send_current_exercise(session['exercises'][filled])
        return
    try:
        exercises, session_id = ods_ops.generate_training()
    except Exception as e:
        LOGGER.error(
            "Falha ao gerar sessao tipo=%s",
            type(e).__name__,
        )
        send(f"Não consegui montar o treino: {e}")
        return

    ods_ops.write_session(exercises, session_id)

    if not exercises:
        send("Plano sem exercícios. Veja /planos.", reply_markup=KEYBOARD_START)
        return
    send_current_exercise(exercises[0])


def handle_preview():
    try:
        exercises = ods_ops.preview_training()
    except Exception as e:
        LOGGER.error(
            "Falha ao gerar previa tipo=%s",
            type(e).__name__,
        )
        send(f"Não consegui montar a prévia: {e}")
        return

    send(_format_training_msg(exercises))


def handle_training_b():
    try:
        exercises = ods_ops.build_training_b()
    except Exception as e:
        LOGGER.error(
            "Falha ao gerar treino B tipo=%s",
            type(e).__name__,
        )
        send(f"Não consegui montar o Treino B: {e}")
        return

    send(_format_training_b_msg(exercises))


def handle_exercises():
    try:
        exercises = ods_ops.read_exercises()
        send(_format_exercises_msg(exercises))
    except Exception as exc:
        LOGGER.error("Falha ao listar exercicios tipo=%s", type(exc).__name__)
        send("Não consegui listar os exercícios.")


def handle_volume():
    try:
        exercises = ods_ops.read_exercises()
        muscle_groups = ods_ops.read_muscle_groups()
        muscle_sets = {}
        for ex in exercises:
            groups = muscle_groups.get(ex["name"], [])
            muscles = [group["muscle_group"] for group in groups] or ["Outros"]
            for muscle in muscles:
                muscle_sets[muscle] = muscle_sets.get(muscle, 0) + ex["sets"]
        lines = ["<b>Séries do treino atual</b>"]
        for muscle, sets in sorted(muscle_sets.items()):
            lines.append(f"{muscle}: {sets}")
        send("\n".join(lines))
    except Exception as exc:
        LOGGER.error("Falha ao calcular volume tipo=%s", type(exc).__name__)
        send("Não consegui calcular o volume.")


def handle_plans():
    plans = db_ops.list_training_plans()
    if not plans:
        send("Nenhum plano cadastrado.")
        return
    lines = [
        f"<b>{escape(plan['name'])}</b> (atual)" if plan["active"] else escape(plan["name"])
        for plan in plans
    ]
    lines.append("\nTrocar: <code>/plano NOME</code>")
    send("\n".join(lines))


def handle_select_plan(text):
    parts = text.strip().split(maxsplit=1)
    if len(parts) < 2:
        handle_plans()
        return
    name = parts[1].strip()
    if db_ops.set_active_training_plan(name):
        send(f"Plano: <b>{escape(name)}</b>")
    else:
        send(f"Plano não encontrado: <b>{escape(name)}</b>. Veja /planos.")


def handle_dashboard():
    try:
        dashboard.salvar_dashboard(DASHBOARD_OUTPUT)
        send("Dashboard atualizado")
    except Exception as exc:
        LOGGER.error("Falha ao atualizar dashboard tipo=%s", type(exc).__name__)
        send("Não consegui atualizar o dashboard.")


def _format_diet_meal(meal, items):
    lines = [f"<b>{escape(meal)}</b>"]
    lines.extend(
        f"{escape(item['name'])}: {dashboard._fmt_quantidade(item['quantity'], item['unit'])}"
        for item in items
    )
    return "\n".join(lines)


def _format_diet_macro_line(label, key, unit, totals, targets, casas=0):
    total = float(totals.get(key) or 0)
    target = targets.get(key) if targets else None
    formatar = dashboard._fmt_decimal
    if target:
        percentual = total / target * 100
        return (
            f"{label}: <b>{formatar(total, casas)}/{formatar(target, casas)} {unit}</b> "
            f"({formatar(percentual, 0)}%)"
        )
    return f"{label}: <b>{formatar(total, casas)} {unit}</b>"


def handle_diet():
    entries = db_ops.list_diet_entries()
    if not entries:
        send("Nenhuma dieta cadastrada.")
        return

    meals = {}
    for entry in entries:
        meals.setdefault(entry["meal"], []).append(entry)

    lines = []
    for meal, items in meals.items():
        lines.append(_format_diet_meal(meal, items) + "\n")

    totals_and_targets = db_ops.get_diet_totals()
    totals = totals_and_targets["totals"]
    targets = totals_and_targets["targets"] or {}

    lines.append(_format_diet_macro_line("Calorias", "calories", "kcal", totals, targets))
    lines.append(_format_diet_macro_line("Proteína", "protein_g", "g", totals, targets))
    lines.append(_format_diet_macro_line("Carboidrato", "carbo_g", "g", totals, targets))
    lines.append(_format_diet_macro_line("Gordura", "fat_g", "g", totals, targets))
    send("\n".join(lines))


def handle_weight(text):
    parts = text.strip().split(maxsplit=1)
    if len(parts) == 2:
        try:
            weight = float(parts[1].strip().replace(",", "."))
        except ValueError:
            send("Use <code>/peso 118,5</code>")
            return
        try:
            entry = db_ops.add_body_weight(weight)
        except ValueError as exc:
            send(f"{exc}\nUse <code>/peso 118,5</code>.")
            return
        send(f"Peso: <b>{_format_body_weight(entry['weight_kg'])} kg</b>")
        return

    history = db_ops.list_body_weights(limit=5)
    if not history:
        send("Nenhum peso ainda. Use <code>/peso 118,5</code>.")
        return

    send("\n".join(
        f"{_format_weight_date(item['recorded_at'])}: <b>{_format_body_weight(item['weight_kg'])} kg</b>"
        for item in history
    ))


def handle_waist(text):
    parts = text.strip().split(maxsplit=1)
    if len(parts) == 2:
        try:
            circumference = float(parts[1].strip().replace(",", "."))
        except ValueError:
            send("Use <code>/cintura 110,5</code>")
            return
        try:
            entry = db_ops.add_waist_measurement(circumference)
        except ValueError as exc:
            send(f"{exc}\nUse <code>/cintura 110,5</code>.")
            return
        send(f"Cintura: <b>{_format_body_weight(entry['circumference_cm'])} cm</b>")
        return

    history = db_ops.list_waist_measurements(limit=5)
    if not history:
        send("Nenhuma medida ainda. Use <code>/cintura 110,5</code>.")
        return

    send("\n".join(
        f"{_format_weight_date(item['recorded_at'])}: <b>{_format_body_weight(item['circumference_cm'])} cm</b>"
        for item in history
    ))


def handle(text, session):
    text = text.strip()
    exercises = session.get("exercises", [])

    if not exercises or "log_id" not in exercises[0]:
        send("Sessão em formato antigo. Toque em Iniciar treino.")
        return

    log_ids = [ex["log_id"] for ex in exercises]
    total = len(exercises)
    filled = db_ops.count_filled(log_ids)

    if text.lower() == "/status":
        if filled >= total:
            send_completion()
        else:
            send_current_exercise(exercises[filled])
        return

    if text.lower() == "/desfazer":
        if filled == 0:
            send("Nada para desfazer.")
            return
        last_ex = exercises[filled - 1]
        db_ops.update_log_weight(last_ex["log_id"], None, None)
        send_current_exercise(last_ex)
        return

    if filled >= total:
        send_completion()
        return

    parts = text.replace(",", ".").split()
    try:
        side = float(parts[0])
        rpe = int(parts[1]) if len(parts) > 1 else None
    except (ValueError, IndexError):
        send("Envie o peso de cada lado e o RPE: <code>10 8</code>")
        return

    ex = exercises[filled]
    db_ops.update_log_weight(ex["log_id"], ods_ops.weight_from_side(ex["name"], side), rpe)
    new_filled = filled + 1

    if new_filled >= total:
        send_completion()
    else:
        nxt = exercises[new_filled]
        send_current_exercise(nxt)


def main():
    configure_logging()
    if not TOKEN:
        LOGGER.error("TELEGRAM_TOKEN nao encontrado no .env")
        return

    offset = 0
    retry_delay = POLL_RETRY_INITIAL
    LOGGER.info("Bot Limulus em polling. Use Ctrl+C para parar.")

    try:
        while True:
            try:
                updates = get_updates(offset)
                retry_delay = POLL_RETRY_INITIAL
            except TelegramConfigurationError as exc:
                LOGGER.error("Polling encerrado: %s", exc)
                return
            except TelegramTemporaryError as exc:
                LOGGER.warning(
                    "Falha temporaria no polling tipo=%s espera=%ss",
                    exc,
                    retry_delay,
                )
                time.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, POLL_RETRY_MAX)
                continue

            for update in updates:
                offset = update["update_id"] + 1
                if 'callback_query' in update:
                    try:
                        handle_rpe_callback(update['callback_query'])
                    except Exception as exc:
                        LOGGER.error("Falha no clique RPE tipo=%s", type(exc).__name__)
                        send("Não registrei. Use /status.")
                    continue
                msg = update.get("message", {})
                chat_id = str(msg.get("chat", {}).get("id", ""))
                text = msg.get("text", "")

                if chat_id != CHAT_ID or not text:
                    continue

                lower = text.strip().lower()
                command = _command_name(text)
                LOGGER.info("Comando recebido comando=%s", command)

                if lower == "/ajuda":
                    send(
                        "/status: exercício atual\n"
                        "/desfazer: volta um exercício\n"
                        "/prever: próximo treino\n"
                        "/treinob: treino na garagem\n"
                        "/aquecimento\n"
                        "/exercicios\n"
                        "/volume\n"
                        "/planos\n"
                        "/dieta\n"
                        "/peso 118,5\n"
                        "/cintura 110,5\n"
                        "/dashboard\n\n"
                        "Usou outro peso? Envie o de cada lado e o RPE: <code>10 8</code>",
                        reply_markup=KEYBOARD_START,
                    )
                    continue

                if lower == "/exercicios":
                    handle_exercises()
                    continue

                if lower == "/volume":
                    handle_volume()
                    continue

                if lower == "/dashboard":
                    handle_dashboard()
                    continue

                if lower == "/planos":
                    handle_plans()
                    continue

                if lower == "/plano" or lower.startswith("/plano "):
                    handle_select_plan(text)
                    continue

                if lower == "/peso" or lower.startswith("/peso "):
                    handle_weight(text)
                    continue

                if lower == "/cintura" or lower.startswith("/cintura "):
                    handle_waist(text)
                    continue

                if lower == "/aquecimento":
                    send(
                        "1. Marcha rápida ou polichinelo leve: 60 s\n"
                        "2. Círculos de braço e abrir/fechar braços: 30 s\n"
                        "3. Rotação de tronco: 30 s\n"
                        "4. Agachamento livre: 1x10\n"
                        "5. Afundo alternado ou passada para trás: 1x6 por perna\n"
                        "6. Bom dia sem peso ou com barra vazia: 1x10\n"
                        "7. Flexão fácil: 1x5-8\n"
                        "8. Prancha com toque no ombro: 10 toques"
                    )
                    continue

                if lower in {"/gerar", TECLADO_TREINO.lower(), TECLADO_TREINO_ANTIGO.lower()}:
                    try:
                        handle_generate()
                    except Exception as exc:
                        LOGGER.error("Falha ao iniciar treino tipo=%s", type(exc).__name__)
                        send("Não consegui abrir o treino. Use /status.")
                    continue

                if lower == "/prever":
                    handle_preview()
                    continue

                if lower == "/treinob":
                    handle_training_b()
                    continue

                if lower in {"/dieta", TECLADO_DIETA.lower(), TECLADO_DIETA_ANTIGO.lower()}:
                    try:
                        handle_diet()
                    except Exception as exc:
                        LOGGER.error("Falha ao mostrar dieta tipo=%s", type(exc).__name__)
                        send("Não consegui abrir a dieta.")
                    continue

                if not _is_session_input(text):
                    send("Não entendi. Veja /ajuda.", reply_markup=KEYBOARD_START)
                    continue

                try:
                    session = load_session()
                except Exception as exc:
                    LOGGER.error(
                        "Falha ao carregar sessao comando=%s tipo=%s",
                        command,
                        type(exc).__name__,
                    )
                    send("Não consegui carregar o treino.")
                    continue
                if session is None:
                    LOGGER.info("Comando sem sessao ativa comando=%s", command)
                    send("Nenhum treino aberto. Toque em Iniciar treino.", reply_markup=KEYBOARD_START)
                    continue

                LOGGER.info(
                    "Comando associado a sessao comando=%s session_id=%s",
                    command,
                    session.get("session_id"),
                )
                try:
                    handle(text, session)
                except Exception as exc:
                    LOGGER.error(
                        "Falha ao processar comando=%s session_id=%s tipo=%s",
                        command,
                        session.get("session_id"),
                        type(exc).__name__,
                    )
                    send("O comando falhou.")
    except KeyboardInterrupt:
        LOGGER.info("Bot encerrado pelo usuario.")


if __name__ == "__main__":
    main()
