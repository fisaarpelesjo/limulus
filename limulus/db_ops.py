"""Operacoes SQLite para os dados do Limulus."""

import sqlite3
from datetime import datetime, timedelta, timezone
from itertools import groupby
from pathlib import Path
from uuid import uuid4

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DB_PATH = DATA_DIR / "limulus.db"
SCHEMA_VERSION = 17


def agora_brasilia():
    return datetime.now(timezone(timedelta(hours=-3)))


# Dois treinos de corpo inteiro que alternam (schema 17), para 2 a 3 sessoes por
# semana: foco em hipertrofia do tronco e bracos, com um exercicio de perna por
# treino. Cada exercicio usa sempre as mesmas series e repeticoes nos dois, para
# que a progressao por RPE nao seja trocada pela conversao por repeticoes.
DEFAULT_EXERCISES = [
    {"name": "Supino reto (barra)", "sets": 4, "reps": 12},
    {"name": "Remada curvada (barra)", "sets": 4, "reps": 12},
    {"name": "Agachamento Zercher", "sets": 3, "reps": 12},
    {"name": "Desenvolvimento (barra em pé)", "sets": 3, "reps": 12},
    {"name": "Elevação lateral", "sets": 3, "reps": 15},
    {"name": "Rosca direta", "sets": 3, "reps": 15},
    {"name": "Tríceps testa", "sets": 3, "reps": 15},
]

WEEKLY_PLANS = {
    "A": DEFAULT_EXERCISES,
    "B": [
        {"name": "Supino inclinado (barra)", "sets": 4, "reps": 12},
        {"name": "Remada apoiada no banco (barras 40 cm)", "sets": 4, "reps": 12},
        {"name": "Levantamento Terra Romeno", "sets": 3, "reps": 12},
        {"name": "Pullover (barra)", "sets": 3, "reps": 15},
        {"name": "Elevação lateral", "sets": 3, "reps": 15},
        {"name": "Rosca direta", "sets": 3, "reps": 15},
        {"name": "Tríceps testa", "sets": 3, "reps": 15},
    ],
}

# Planos que alternam automaticamente ao concluir uma sessao.
PLAN_ROTATION = {"A": "B", "B": "A"}

DEFAULT_MUSCLE_GROUPS = {
    "Agachamento (barra)": [
        ("Quadriceps", "principal"),
        ("Gluteos", "secundario"),
    ],
    "Agachamento com barra nas costas": [
        ("Quadriceps", "principal"),
        ("Gluteos", "secundario"),
        ("Core", "secundario"),
    ],
    "Agachamento Zercher": [
        ("Quadriceps", "principal"),
        ("Gluteos", "secundario"),
        ("Core", "secundario"),
    ],
    "Agachamento sumô com barra à frente": [
        ("Adutores", "principal"),
        ("Quadriceps", "secundario"),
        ("Gluteos", "secundario"),
    ],
    "Zercher squat": [
        ("Quadriceps", "principal"),
        ("Gluteos", "secundario"),
        ("Core", "secundario"),
    ],
    "Supino reto (barra)": [("Peitoral", "principal")],
    "Supino reto back-off": [("Peitoral", "principal")],
    "Supino inclinado (barra)": [
        ("Peitoral", "principal"),
        ("Deltoide anterior", "secundario"),
        ("Triceps", "secundario"),
    ],
    "Supino fechado (barra)": [
        ("Triceps", "principal"),
        ("Peitoral", "secundario"),
        ("Deltoide anterior", "secundario"),
    ],
    "Remada curvada (barra)": [("Dorsais", "principal")],
    "Desenvolvimento (barra em pé)": [("Deltoide anterior", "principal")],
    "Desenvolvimento (barra em pe)": [("Deltoide anterior", "principal")],
    "Levantamento Terra Romeno": [
        ("Posteriores", "principal"),
        ("Gluteos", "secundario"),
    ],
    "Pullover (barra)": [("Dorsais", "principal")],
    "Remada alta (barra)": [
        ("Deltoide lateral", "principal"),
        ("Trapezio", "secundario"),
    ],
    "Remada curvada alta no peito (barra)": [
        ("Deltoide posterior", "principal"),
        ("Trapezio", "secundario"),
    ],
    "Remada apoiada no banco (barras 40 cm)": [
        ("Dorsais", "principal"),
        ("Trapezio", "secundario"),
        ("Biceps", "secundario"),
    ],
    "Crucifixo invertido apoiado (barras 40 cm)": [
        ("Deltoide posterior", "principal"),
        ("Trapezio", "secundario"),
    ],
    "Elevação lateral": [("Deltoide lateral", "principal")],
    "Elevacao lateral": [("Deltoide lateral", "principal")],
    "Crucifixo invertido": [("Deltoide posterior", "principal")],
    "Encolhimento com barra": [("Trapezio", "principal")],
    "Rosca direta": [("Biceps", "principal")],
    "Rosca martelo (barra H)": [
        ("Biceps", "principal"),
        ("Antebraco", "secundario"),
    ],
    "Rosca inversa (barra)": [
        ("Antebraco", "principal"),
        ("Biceps", "secundario"),
    ],
    "Rosca de punho atrás das costas (barra)": [("Antebraco", "principal")],
    "Rosca de punho (barra)": [("Antebraco", "principal")],
    "Rosca de punho reversa (barra)": [("Antebraco", "principal")],
    "Wrist curl (barra)": [("Antebraco", "principal")],
    "Reverse wrist curl (barra)": [("Antebraco", "principal")],
    "Tríceps testa": [("Triceps", "principal")],
    "Triceps testa": [("Triceps", "principal")],
}


def _connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA_V1_STATEMENTS = (
    """
            CREATE TABLE IF NOT EXISTS exercises (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                sets INTEGER NOT NULL,
                reps INTEGER NOT NULL,
                sort_order INTEGER NOT NULL UNIQUE,
                active INTEGER NOT NULL DEFAULT 1
            )
            """,
    """
            CREATE TABLE IF NOT EXISTS training_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                training_type TEXT NOT NULL DEFAULT 'TREINO'
            )
            """,
    """
            CREATE TABLE IF NOT EXISTS training_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL REFERENCES training_sessions(id),
                exercise_name TEXT NOT NULL,
                sets INTEGER NOT NULL,
                reps INTEGER NOT NULL,
                weight REAL,
                rpe REAL,
                sort_order INTEGER NOT NULL DEFAULT 0
            )
            """,
    """
            CREATE TABLE IF NOT EXISTS foods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                unit TEXT NOT NULL,
                serving_g REAL NOT NULL DEFAULT 100,
                protein_g REAL NOT NULL DEFAULT 0,
                carbo_g REAL NOT NULL DEFAULT 0,
                fat_g REAL NOT NULL DEFAULT 0,
                calories REAL NOT NULL DEFAULT 0,
                fiber_g REAL NOT NULL DEFAULT 0,
                omega3_g REAL NOT NULL DEFAULT 0,
                potassium_mg REAL NOT NULL DEFAULT 0,
                magnesium_mg REAL NOT NULL DEFAULT 0,
                zinc_mg REAL NOT NULL DEFAULT 0,
                vitamin_d_ui REAL NOT NULL DEFAULT 0
            )
            """,
    """
            CREATE TABLE IF NOT EXISTS diet_targets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                protein_g REAL,
                carbo_g REAL,
                fat_g REAL,
                calories REAL,
                fiber_g REAL,
                omega3_g REAL,
                potassium_mg REAL,
                magnesium_mg REAL,
                zinc_mg REAL,
                vitamin_d_ui REAL
            )
            """,
    """
            CREATE TABLE IF NOT EXISTS diet_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                meal TEXT NOT NULL,
                food_id INTEGER NOT NULL REFERENCES foods(id),
                quantity REAL NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0
            )
            """,
)

SCHEMA_V2_STATEMENTS = (
    """
    CREATE INDEX IF NOT EXISTS idx_training_logs_session_pending
    ON training_logs (session_id, weight, sort_order)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_training_logs_exercise_history
    ON training_logs (exercise_name, id)
    """,
)

SCHEMA_V3_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS exercise_muscle_groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exercise_name TEXT NOT NULL,
        muscle_group TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('principal', 'secundario')),
        sort_order INTEGER NOT NULL DEFAULT 0,
        UNIQUE (exercise_name, muscle_group)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_exercise_muscle_groups_exercise
    ON exercise_muscle_groups (exercise_name, sort_order)
    """,
)

SCHEMA_V4_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS training_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        active INTEGER NOT NULL DEFAULT 0,
        sort_order INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS training_plan_exercises (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plan_id INTEGER NOT NULL REFERENCES training_plans(id) ON DELETE CASCADE,
        exercise_name TEXT NOT NULL,
        sets INTEGER NOT NULL,
        reps INTEGER NOT NULL,
        sort_order INTEGER NOT NULL,
        UNIQUE (plan_id, sort_order)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_training_plan_exercises_plan
    ON training_plan_exercises (plan_id, sort_order)
    """,
)

SCHEMA_V5_STATEMENTS = (
    """
    UPDATE exercises
    SET sort_order = sort_order + 100
    WHERE sort_order >= 2
      AND NOT EXISTS (
          SELECT 1
          FROM exercises
          WHERE name = 'Agachamento sumô com barra à frente'
      )
    """,
    """
    INSERT OR IGNORE INTO exercises (name, sets, reps, sort_order, active)
    SELECT 'Agachamento sumô com barra à frente', 3, 10, 2, 1
    WHERE EXISTS (SELECT 1 FROM exercises)
    """,
    """
    UPDATE exercises
    SET sort_order = sort_order - 99
    WHERE sort_order >= 102
    """,
    """
    UPDATE training_plan_exercises
    SET sort_order = sort_order + 100
    WHERE sort_order >= 1
      AND plan_id IN (SELECT id FROM training_plans WHERE active = 1)
      AND NOT EXISTS (
          SELECT 1
          FROM training_plan_exercises AS existing
          WHERE existing.plan_id = training_plan_exercises.plan_id
            AND existing.exercise_name = 'Agachamento sumô com barra à frente'
      )
    """,
    """
    INSERT OR IGNORE INTO training_plan_exercises
        (plan_id, exercise_name, sets, reps, sort_order)
    SELECT id, 'Agachamento sumô com barra à frente', 3, 10, 1
    FROM training_plans AS plan
    WHERE active = 1
      AND EXISTS (
          SELECT 1
          FROM training_plan_exercises
          WHERE plan_id = plan.id
      )
    """,
    """
    UPDATE training_plan_exercises
    SET sort_order = sort_order - 99
    WHERE sort_order >= 101
      AND plan_id IN (SELECT id FROM training_plans WHERE active = 1)
    """,
)

SCHEMA_V6_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS body_weights (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        weight_kg REAL NOT NULL CHECK (weight_kg BETWEEN 30 AND 400),
        recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        source TEXT NOT NULL DEFAULT 'telegram'
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_body_weights_recorded_at
    ON body_weights (recorded_at DESC, id DESC)
    """,
)

SCHEMA_V7_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS waist_measurements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        circumference_cm REAL NOT NULL CHECK (circumference_cm BETWEEN 40 AND 250),
        recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        source TEXT NOT NULL DEFAULT 'telegram'
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_waist_measurements_recorded_at
    ON waist_measurements (recorded_at DESC, id DESC)
    """,
)

SCHEMA_V8_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS body_profile (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        height_cm REAL NOT NULL CHECK (height_cm BETWEEN 100 AND 250),
        age_years INTEGER NOT NULL CHECK (age_years BETWEEN 10 AND 120),
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
)

SCHEMA_V9_STATEMENTS = (
    """
    ALTER TABLE foods
    ADD COLUMN vitamin_b6_mg REAL NOT NULL DEFAULT 0
    """,
    """
    ALTER TABLE diet_targets
    ADD COLUMN vitamin_b6_mg REAL
    """,
)

SCHEMA_V10_STATEMENTS = (
    """
    UPDATE exercises
    SET name = 'Agachamento com barra nas costas'
    WHERE name = 'Agachamento Zercher'
    """,
    """
    UPDATE training_plan_exercises
    SET exercise_name = 'Agachamento com barra nas costas'
    WHERE exercise_name = 'Agachamento Zercher'
    """,
)

SCHEMA_V11_STATEMENTS = (
    """
    UPDATE exercises
    SET name = 'Rosca inversa (barra)', sets = 3, reps = 8
    WHERE name = 'Rosca martelo (barra H)'
    """,
    """
    UPDATE training_plan_exercises
    SET exercise_name = 'Rosca inversa (barra)', sets = 3, reps = 8
    WHERE exercise_name = 'Rosca martelo (barra H)'
    """,
)

SCHEMA_V12_STATEMENTS = (
    """
    INSERT OR IGNORE INTO exercises (name, sets, reps, sort_order, active)
    SELECT 'Rosca de punho atrás das costas (barra)', 3, 12,
           COALESCE(MAX(sort_order), 0) + 1, 1
    FROM exercises
    WHERE EXISTS (SELECT 1 FROM training_plans WHERE active = 1)
    HAVING COUNT(*) > 0
    """,
    """
    INSERT INTO training_plan_exercises
        (plan_id, exercise_name, sets, reps, sort_order)
    SELECT tp.id, 'Rosca de punho atrás das costas (barra)', 3, 12,
           COALESCE(MAX(tpe.sort_order), 0) + 1
    FROM training_plans AS tp
    LEFT JOIN training_plan_exercises AS tpe ON tpe.plan_id = tp.id
    WHERE tp.active = 1
      AND NOT EXISTS (
          SELECT 1 FROM training_plan_exercises AS existente
          WHERE existente.plan_id = tp.id
            AND existente.exercise_name = 'Rosca de punho atrás das costas (barra)'
      )
    GROUP BY tp.id
    """,
)

SCHEMA_V13_STATEMENTS = (
    "ALTER TABLE training_sessions ADD COLUMN started_at TEXT",
    "ALTER TABLE training_sessions ADD COLUMN completed_at TEXT",
    """
    CREATE TABLE training_buttons (
        token TEXT PRIMARY KEY,
        log_id INTEGER NOT NULL REFERENCES training_logs(id),
        weight REAL NOT NULL,
        active INTEGER NOT NULL DEFAULT 1
    )
    """,
    "CREATE INDEX idx_training_buttons_log ON training_buttons(log_id)",
)

SCHEMA_V14_STATEMENTS = (
    """
    UPDATE training_plans
    SET name = 'Forca', active = 0, sort_order = 2
    WHERE name = 'A'
      AND EXISTS (SELECT 1 FROM training_plan_exercises WHERE plan_id = training_plans.id)
      AND NOT EXISTS (SELECT 1 FROM training_plans WHERE name = 'Forca')
    """,
    """
    INSERT OR IGNORE INTO training_plans (name, active, sort_order)
    VALUES ('A', 0, 0), ('B', 0, 1)
    """,
    """
    DELETE FROM training_plan_exercises
    WHERE plan_id IN (SELECT id FROM training_plans WHERE name IN ('A', 'B'))
    """,
    """
    INSERT INTO training_plan_exercises
        (plan_id, exercise_name, sets, reps, sort_order)
    SELECT p.id, v.column1, v.column2, v.column3, v.column4
    FROM training_plans AS p, (VALUES
        ('Agachamento com barra nas costas', 3, 8, 0),
        ('Supino reto (barra)', 3, 8, 1),
        ('Remada curvada (barra)', 3, 10, 2),
        ('Desenvolvimento (barra em pé)', 3, 10, 3),
        ('Tríceps testa', 3, 12, 4),
        ('Rosca inversa (barra)', 3, 12, 5)
    ) AS v
    WHERE p.name = 'A'
    """,
    """
    INSERT INTO training_plan_exercises
        (plan_id, exercise_name, sets, reps, sort_order)
    SELECT p.id, v.column1, v.column2, v.column3, v.column4
    FROM training_plans AS p, (VALUES
        ('Levantamento Terra Romeno', 3, 8, 0),
        ('Supino inclinado (barra)', 3, 10, 1),
        ('Remada curvada (barra)', 3, 10, 2),
        ('Agachamento sumô com barra à frente', 3, 12, 3),
        ('Remada curvada alta no peito (barra)', 3, 12, 4),
        ('Rosca de punho atrás das costas (barra)', 3, 12, 5)
    ) AS v
    WHERE p.name = 'B'
    """,
    "UPDATE training_plans SET active = CASE WHEN name = 'A' THEN 1 ELSE 0 END",
)

SCHEMA_V15_STATEMENTS = (
    """
    INSERT OR IGNORE INTO training_plans (name, active, sort_order)
    VALUES ('C', 0, 2), ('D', 0, 3), ('E', 0, 4)
    """,
    "UPDATE training_plans SET sort_order = 5 WHERE name = 'Forca'",
    """
    DELETE FROM training_plan_exercises
    WHERE plan_id IN (
        SELECT id FROM training_plans WHERE name IN ('A', 'B', 'C', 'D', 'E')
    )
    """,
    """
    INSERT INTO training_plan_exercises
        (plan_id, exercise_name, sets, reps, sort_order)
    SELECT p.id, v.column2, v.column3, v.column4, v.column5
    FROM training_plans AS p
    JOIN (VALUES
        ('A', 'Supino reto (barra)', 3, 12, 0),
        ('A', 'Supino inclinado (barra)', 3, 12, 1),
        ('A', 'Desenvolvimento (barra em pé)', 3, 12, 2),
        ('A', 'Elevação lateral', 4, 15, 3),
        ('A', 'Tríceps testa', 3, 15, 4),
        ('B', 'Remada curvada (barra)', 3, 12, 0),
        ('B', 'Remada curvada alta no peito (barra)', 3, 15, 1),
        ('B', 'Pullover (barra)', 3, 15, 2),
        ('B', 'Rosca direta', 3, 15, 3),
        ('B', 'Rosca inversa (barra)', 3, 15, 4),
        ('C', 'Agachamento Zercher', 3, 12, 0),
        ('C', 'Levantamento Terra Romeno', 3, 12, 1),
        ('C', 'Agachamento sumô com barra à frente', 3, 12, 2),
        ('C', 'Rosca de punho atrás das costas (barra)', 3, 15, 3),
        ('D', 'Supino inclinado (barra)', 3, 12, 0),
        ('D', 'Supino reto (barra)', 3, 12, 1),
        ('D', 'Desenvolvimento (barra em pé)', 3, 12, 2),
        ('D', 'Elevação lateral', 4, 15, 3),
        ('D', 'Tríceps testa', 3, 15, 4),
        ('E', 'Remada apoiada no banco (barras 40 cm)', 3, 12, 0),
        ('E', 'Pullover (barra)', 3, 15, 1),
        ('E', 'Levantamento Terra Romeno', 3, 12, 2),
        ('E', 'Crucifixo invertido apoiado (barras 40 cm)', 3, 15, 3),
        ('E', 'Rosca direta', 3, 15, 4)
    ) AS v ON v.column1 = p.name
    """,
    "UPDATE training_plans SET active = CASE WHEN name = 'A' THEN 1 ELSE 0 END",
)

# Schema 16: estado do jogo estilo JRPG. EXP, nivel e conquistas continuam
# derivados do historico; aqui fica so o que nao da para derivar: compras na
# loja, pausas declaradas e chaves simples (como a mensagem fixada do HUD).
SCHEMA_V16_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS jogo_estado (
        chave TEXT PRIMARY KEY,
        valor TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS jogo_compras (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item TEXT NOT NULL,
        ouro INTEGER NOT NULL CHECK (ouro >= 0),
        criado_em TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS jogo_pausas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        inicio TEXT NOT NULL,
        fim TEXT,
        motivo TEXT
    )
    """,
)

# Schema 17: troca a divisao A-E por dois treinos de corpo inteiro. As sessoes e
# os logs antigos nao mudam.
SCHEMA_V17_STATEMENTS = (
    """
    DELETE FROM training_plan_exercises
    WHERE plan_id IN (
        SELECT id FROM training_plans WHERE name IN ('A', 'B', 'C', 'D', 'E')
    )
    """,
    "DELETE FROM training_plans WHERE name IN ('C', 'D', 'E')",
    """
    INSERT OR IGNORE INTO training_plans (name, active, sort_order)
    VALUES ('A', 0, 0), ('B', 0, 1)
    """,
    """
    INSERT INTO training_plan_exercises
        (plan_id, exercise_name, sets, reps, sort_order)
    SELECT p.id, v.column2, v.column3, v.column4, v.column5
    FROM training_plans AS p
    JOIN (VALUES
        ('A', 'Supino reto (barra)', 4, 12, 0),
        ('A', 'Remada curvada (barra)', 4, 12, 1),
        ('A', 'Agachamento Zercher', 3, 12, 2),
        ('A', 'Desenvolvimento (barra em pé)', 3, 12, 3),
        ('A', 'Elevação lateral', 3, 15, 4),
        ('A', 'Rosca direta', 3, 15, 5),
        ('A', 'Tríceps testa', 3, 15, 6),
        ('B', 'Supino inclinado (barra)', 4, 12, 0),
        ('B', 'Remada apoiada no banco (barras 40 cm)', 4, 12, 1),
        ('B', 'Levantamento Terra Romeno', 3, 12, 2),
        ('B', 'Pullover (barra)', 3, 15, 3),
        ('B', 'Elevação lateral', 3, 15, 4),
        ('B', 'Rosca direta', 3, 15, 5),
        ('B', 'Tríceps testa', 3, 15, 6)
    ) AS v ON v.column1 = p.name
    """,
    "UPDATE training_plans SET active = CASE WHEN name = 'A' THEN 1 ELSE 0 END",
)

MIGRATIONS = {
    1: SCHEMA_V1_STATEMENTS,
    2: SCHEMA_V2_STATEMENTS,
    3: SCHEMA_V3_STATEMENTS,
    4: SCHEMA_V4_STATEMENTS,
    5: SCHEMA_V5_STATEMENTS,
    6: SCHEMA_V6_STATEMENTS,
    7: SCHEMA_V7_STATEMENTS,
    8: SCHEMA_V8_STATEMENTS,
    9: SCHEMA_V9_STATEMENTS,
    10: SCHEMA_V10_STATEMENTS,
    11: SCHEMA_V11_STATEMENTS,
    12: SCHEMA_V12_STATEMENTS,
    13: SCHEMA_V13_STATEMENTS,
    14: SCHEMA_V14_STATEMENTS,
    15: SCHEMA_V15_STATEMENTS,
    16: SCHEMA_V16_STATEMENTS,
    17: SCHEMA_V17_STATEMENTS,
}


def get_schema_version(conn=None):
    owns_connection = conn is None
    connection = conn or _connect()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        row = connection.execute(
            "SELECT COALESCE(MAX(version), 0) AS version FROM schema_migrations"
        ).fetchone()
        return int(row["version"])
    finally:
        if owns_connection:
            connection.close()


def init_db():
    with _connect() as conn:
        current_version = get_schema_version(conn)
        if current_version > SCHEMA_VERSION:
            raise RuntimeError(
                f"Banco usa esquema {current_version}, mas o codigo suporta ate "
                f"{SCHEMA_VERSION}."
            )

        for version in range(current_version + 1, SCHEMA_VERSION + 1):
            statements = MIGRATIONS.get(version)
            if statements is None:
                raise RuntimeError(f"Migracao de esquema ausente para a versao {version}.")
            for statement in statements:
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations (version) VALUES (?)",
                (version,),
            )
        _seed_default_muscle_groups(conn)
        _seed_default_training_plan(conn)


def add_body_weight(weight_kg, source="telegram", recorded_at=None):
    weight = float(weight_kg)
    if not 30 <= weight <= 400:
        raise ValueError("O peso deve ficar entre 30 e 400 kg.")

    timestamp = recorded_at or datetime.now().isoformat(
        sep=" ",
        timespec="seconds",
    )
    init_db()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO body_weights (weight_kg, recorded_at, source)
            VALUES (?, ?, ?)
            """,
            (weight, timestamp, source),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM body_weights WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
        return dict(row)


def list_body_weights(limit=None):
    init_db()
    query = """
        SELECT id, weight_kg, recorded_at, source
        FROM body_weights
        ORDER BY recorded_at DESC, id DESC
    """
    params = ()
    if limit is not None:
        query += " LIMIT ?"
        params = (int(limit),)
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def get_latest_body_weight():
    weights = list_body_weights(limit=1)
    return weights[0] if weights else None


def add_waist_measurement(circumference_cm, source="telegram", recorded_at=None):
    circumference = float(circumference_cm)
    if not 40 <= circumference <= 250:
        raise ValueError("A circunferência deve ficar entre 40 e 250 cm.")

    timestamp = recorded_at or datetime.now().isoformat(
        sep=" ",
        timespec="seconds",
    )
    init_db()
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO waist_measurements
                (circumference_cm, recorded_at, source)
            VALUES (?, ?, ?)
            """,
            (circumference, timestamp, source),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM waist_measurements WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
        return dict(row)


def list_waist_measurements(limit=None):
    init_db()
    query = """
        SELECT id, circumference_cm, recorded_at, source
        FROM waist_measurements
        ORDER BY recorded_at DESC, id DESC
    """
    params = ()
    if limit is not None:
        query += " LIMIT ?"
        params = (int(limit),)
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def get_latest_waist_measurement():
    measurements = list_waist_measurements(limit=1)
    return measurements[0] if measurements else None


def set_body_profile(height_cm, age_years):
    height = float(height_cm)
    age = int(age_years)
    if not 100 <= height <= 250:
        raise ValueError("A altura deve ficar entre 100 e 250 cm.")
    if not 10 <= age <= 120:
        raise ValueError("A idade deve ficar entre 10 e 120 anos.")

    timestamp = datetime.now().isoformat(sep=" ", timespec="seconds")
    init_db()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO body_profile (id, height_cm, age_years, updated_at)
            VALUES (1, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                height_cm = excluded.height_cm,
                age_years = excluded.age_years,
                updated_at = excluded.updated_at
            """,
            (height, age, timestamp),
        )
        row = conn.execute(
            "SELECT height_cm, age_years, updated_at FROM body_profile WHERE id = 1"
        ).fetchone()
        return dict(row)


def get_body_profile():
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT height_cm, age_years, updated_at FROM body_profile WHERE id = 1"
        ).fetchone()
        return dict(row) if row else None


def _seed_default_muscle_groups(conn):
    if get_schema_version(conn) < 3:
        return
    for exercise_name, groups in DEFAULT_MUSCLE_GROUPS.items():
        for sort_order, (muscle_group, role) in enumerate(groups):
            conn.execute(
                """
                INSERT OR IGNORE INTO exercise_muscle_groups
                    (exercise_name, muscle_group, role, sort_order)
                VALUES (?, ?, ?, ?)
                """,
                (exercise_name, muscle_group, role, sort_order),
            )


def _seed_default_training_plan(conn):
    if get_schema_version(conn) < 4:
        return
    plan = conn.execute(
        "SELECT id FROM training_plans WHERE name = 'A'"
    ).fetchone()
    if plan is None:
        cur = conn.execute(
            """
            INSERT INTO training_plans (name, active, sort_order)
            VALUES ('A', 1, 0)
            """
        )
        plan_id = cur.lastrowid
    else:
        plan_id = plan["id"]

    active_plan = conn.execute(
        "SELECT id FROM training_plans WHERE active = 1 LIMIT 1"
    ).fetchone()
    if active_plan is None:
        conn.execute("UPDATE training_plans SET active = 1 WHERE id = ?", (plan_id,))

    count = conn.execute(
        "SELECT COUNT(*) FROM training_plan_exercises WHERE plan_id = ?",
        (plan_id,),
    ).fetchone()[0]
    if count:
        return

    exercises = conn.execute(
        """
        SELECT name, sets, reps
        FROM exercises
        WHERE active = 1
        ORDER BY sort_order
        """
    ).fetchall()
    for sort_order, exercise in enumerate(exercises):
        conn.execute(
            """
            INSERT INTO training_plan_exercises
                (plan_id, exercise_name, sets, reps, sort_order)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                plan_id,
                exercise["name"],
                exercise["sets"],
                exercise["reps"],
                sort_order,
            ),
        )


# --- exercises ---

def _insert_exercises(conn, exercises):
    conn.execute("DELETE FROM exercises")
    for idx, ex in enumerate(exercises, start=1):
        conn.execute(
            """
            INSERT INTO exercises (name, sets, reps, sort_order, active)
            VALUES (?, ?, ?, ?, 1)
            """,
            (ex["name"], int(ex["sets"]), int(ex["reps"]), idx),
        )
    _seed_default_training_plan(conn)


def list_exercises():
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT name, sets, reps
            FROM exercises
            WHERE active = 1
            ORDER BY sort_order ASC
            """
        ).fetchall()
        return [{"name": r["name"], "sets": r["sets"], "reps": r["reps"]} for r in rows]


def get_or_seed_exercises(seed_exercises=None):
    init_db()
    existing = list_exercises()
    if existing:
        return existing

    to_seed = seed_exercises if seed_exercises else DEFAULT_EXERCISES
    with _connect() as conn:
        _insert_exercises(conn, to_seed)
        conn.commit()
    return list_exercises()


def replace_exercises(exercises):
    init_db()
    with _connect() as conn:
        _insert_exercises(conn, exercises)
        conn.commit()


def get_muscle_groups(exercise_name):
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT muscle_group, role
            FROM exercise_muscle_groups
            WHERE exercise_name = ?
            ORDER BY sort_order, id
            """,
            (exercise_name,),
        ).fetchall()
        return [dict(row) for row in rows]


def list_muscle_groups():
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT exercise_name, muscle_group, role
            FROM exercise_muscle_groups
            ORDER BY exercise_name, sort_order, id
            """
        ).fetchall()
    grouped = {}
    for row in rows:
        grouped.setdefault(row["exercise_name"], []).append(
            {
                "muscle_group": row["muscle_group"],
                "role": row["role"],
            }
        )
    return grouped


def list_training_plans():
    get_or_seed_exercises()
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT p.id, p.name, p.active, p.sort_order, COUNT(e.id) AS exercise_count
            FROM training_plans p
            LEFT JOIN training_plan_exercises e ON e.plan_id = p.id
            GROUP BY p.id
            ORDER BY p.sort_order, p.id
            """
        ).fetchall()
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "active": bool(row["active"]),
                "exercise_count": row["exercise_count"],
            }
            for row in rows
        ]


def get_active_training_plan():
    get_or_seed_exercises()
    init_db()
    with _connect() as conn:
        plan = conn.execute(
            """
            SELECT id, name
            FROM training_plans
            WHERE active = 1
            ORDER BY sort_order, id
            LIMIT 1
            """
        ).fetchone()
        if plan is None:
            return None
        exercises = conn.execute(
            """
            SELECT exercise_name AS name, sets, reps
            FROM training_plan_exercises
            WHERE plan_id = ?
            ORDER BY sort_order, id
            """,
            (plan["id"],),
        ).fetchall()
        return {
            "id": plan["id"],
            "name": plan["name"],
            "exercises": [dict(row) for row in exercises],
        }


def replace_training_plan(name, exercises, active=False):
    get_or_seed_exercises()
    init_db()
    normalized_name = name.strip()
    if not normalized_name:
        raise ValueError("Nome do plano nao pode ficar vazio.")
    if not exercises:
        raise ValueError("Plano precisa ter pelo menos um exercicio.")

    with _connect() as conn:
        plan = conn.execute(
            "SELECT id FROM training_plans WHERE name = ?",
            (normalized_name,),
        ).fetchone()
        if plan is None:
            next_order = conn.execute(
                "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM training_plans"
            ).fetchone()[0]
            cur = conn.execute(
                """
                INSERT INTO training_plans (name, active, sort_order)
                VALUES (?, 0, ?)
                """,
                (normalized_name, next_order),
            )
            plan_id = cur.lastrowid
        else:
            plan_id = plan["id"]
            conn.execute(
                "DELETE FROM training_plan_exercises WHERE plan_id = ?",
                (plan_id,),
            )

        for sort_order, exercise in enumerate(exercises):
            conn.execute(
                """
                INSERT INTO training_plan_exercises
                    (plan_id, exercise_name, sets, reps, sort_order)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    plan_id,
                    exercise["name"],
                    int(exercise["sets"]),
                    int(exercise["reps"]),
                    sort_order,
                ),
            )
        if active:
            conn.execute("UPDATE training_plans SET active = 0")
            conn.execute(
                "UPDATE training_plans SET active = 1 WHERE id = ?",
                (plan_id,),
            )
        return plan_id


def set_active_training_plan(name):
    get_or_seed_exercises()
    init_db()
    with _connect() as conn:
        plan = conn.execute(
            """
            SELECT id
            FROM training_plans
            WHERE lower(name) = lower(?)
            """,
            (name.strip(),),
        ).fetchone()
        if plan is None:
            return False
        count = conn.execute(
            "SELECT COUNT(*) FROM training_plan_exercises WHERE plan_id = ?",
            (plan["id"],),
        ).fetchone()[0]
        if count == 0:
            return False
        conn.execute("UPDATE training_plans SET active = 0")
        conn.execute(
            "UPDATE training_plans SET active = 1 WHERE id = ?",
            (plan["id"],),
        )
        return True


# --- training sessions ---

def create_session(date_iso, training_type="TREINO"):
    init_db()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO training_sessions (date, training_type, started_at) VALUES (?, ?, ?)",
            (date_iso, training_type, agora_brasilia().isoformat()),
        )
        conn.commit()
        return cur.lastrowid


def log_exercise(session_id, exercise_name, sets, reps, sort_order):
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO training_logs (session_id, exercise_name, sets, reps, sort_order)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, exercise_name, int(sets), int(reps), sort_order),
        )
        conn.commit()
        return cur.lastrowid


def update_log_weight(log_id, weight, rpe=None):
    with _connect() as conn:
        conn.execute(
            "UPDATE training_logs SET weight=?, rpe=? WHERE id=?",
            (
                float(weight) if weight is not None else None,
                float(rpe) if rpe is not None else None,
                log_id,
            ),
        )
        conn.execute("UPDATE training_buttons SET active=0 WHERE log_id=?", (log_id,))
        session_id = conn.execute("SELECT session_id FROM training_logs WHERE id=?", (log_id,)).fetchone()
        if session_id:
            _atualizar_fim(conn, session_id[0])
        conn.commit()


def _atualizar_fim(conn, session_id):
    pending = conn.execute(
        "SELECT COUNT(*) FROM training_logs WHERE session_id=? AND weight IS NULL", (session_id,)
    ).fetchone()[0]
    if pending:
        conn.execute("UPDATE training_sessions SET completed_at=NULL WHERE id=?", (session_id,))
    else:
        was_open = conn.execute(
            "SELECT completed_at IS NULL FROM training_sessions WHERE id=?", (session_id,)
        ).fetchone()[0]
        conn.execute(
            "UPDATE training_sessions SET completed_at=COALESCE(completed_at, ?) WHERE id=?",
            (agora_brasilia().isoformat(), session_id),
        )
        if was_open:
            _alternar_plano(conn, session_id)


def _alternar_plano(conn, session_id):
    """Ativa o proximo plano da rotacao A/B quando a sessao concluida era do plano ativo."""
    row = conn.execute(
        "SELECT s.training_type FROM training_sessions s "
        "JOIN training_plans p ON p.name = s.training_type AND p.active = 1 "
        "WHERE s.id=?", (session_id,)
    ).fetchone()
    proximo = PLAN_ROTATION.get(row[0]) if row else None
    if proximo is None:
        return
    plano = conn.execute(
        "SELECT p.id FROM training_plans p WHERE p.name=? "
        "AND EXISTS (SELECT 1 FROM training_plan_exercises e WHERE e.plan_id = p.id)",
        (proximo,),
    ).fetchone()
    if plano:
        conn.execute("UPDATE training_plans SET active = CASE WHEN id=? THEN 1 ELSE 0 END", (plano[0],))


def criar_botoes_rpe(log_id, weight):
    """Vincula o clique à carga exibida, inclusive após reiniciar o bot."""
    token = uuid4().hex
    with _connect() as conn:
        conn.execute("INSERT INTO training_buttons (token, log_id, weight) VALUES (?, ?, ?)",
                     (token, log_id, float(weight)))
    return token


def registrar_rpe_botao(token, rpe):
    """Consome uma ação uma única vez e somente no próximo exercício pendente."""
    if rpe not in (7, 8, 9, 10):
        return None
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT b.log_id, b.weight, l.session_id FROM training_buttons b "
            "JOIN training_logs l ON l.id=b.log_id "
            "WHERE b.token=? AND b.active=1 AND l.weight IS NULL", (token,)
        ).fetchone()
        if row is None:
            return None
        latest = conn.execute("SELECT MAX(id) FROM training_sessions").fetchone()[0]
        next_log = conn.execute(
            "SELECT id FROM training_logs WHERE session_id=? AND weight IS NULL ORDER BY sort_order, id LIMIT 1",
            (row['session_id'],),
        ).fetchone()
        if row['session_id'] != latest or not next_log or next_log[0] != row['log_id']:
            return None
        conn.execute("UPDATE training_logs SET weight=?, rpe=? WHERE id=?", (row['weight'], rpe, row['log_id']))
        conn.execute("UPDATE training_buttons SET active=0 WHERE log_id=?", (row['log_id'],))
        _atualizar_fim(conn, row['session_id'])
        return dict(row)


def get_session_timing(session_id):
    with _connect() as conn:
        row = conn.execute("SELECT started_at, completed_at FROM training_sessions WHERE id=?", (session_id,)).fetchone()
        return dict(row) if row else {}


def get_last_weights():
    """Return {exercise_name: last_weight} from most recent entry per exercise."""
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT exercise_name, weight
            FROM training_logs
            WHERE weight IS NOT NULL AND weight > 0
              AND sets > 0
              AND reps > 0
              AND id IN (
                SELECT MAX(id)
                FROM training_logs
                WHERE weight IS NOT NULL AND weight > 0
                  AND sets > 0
                  AND reps > 0
                GROUP BY exercise_name
              )
            """
        ).fetchall()
        return {r["exercise_name"]: r["weight"] for r in rows}


def get_last_performance():
    """Return {exercise_name: {weight, rpe, reps, date}} from most recent entry per exercise."""
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT l.exercise_name, l.weight, l.rpe, l.reps, s.date
            FROM training_logs l
            JOIN training_sessions s ON s.id = l.session_id
            WHERE l.weight IS NOT NULL AND l.weight > 0
              AND l.sets > 0
              AND l.reps > 0
              AND l.id IN (
                SELECT MAX(id)
                FROM training_logs
                WHERE weight IS NOT NULL AND weight > 0
                  AND sets > 0
                  AND reps > 0
                GROUP BY exercise_name
              )
            """
        ).fetchall()
        return {
            r["exercise_name"]: {
                "weight": r["weight"],
                "rpe": r["rpe"],
                "reps": r["reps"],
                "date": r["date"],
            }
            for r in rows
        }


def count_filled(log_ids):
    """Count how many of the given log_ids already have weight set."""
    if not log_ids:
        return 0
    placeholders = ",".join("?" * len(log_ids))
    with _connect() as conn:
        row = conn.execute(
            f"SELECT COUNT(*) FROM training_logs WHERE id IN ({placeholders}) AND weight IS NOT NULL",
            list(log_ids),
        ).fetchone()
        return row[0]


def get_latest_incomplete_session():
    """Retorna a sessao mais recente que possui logs pendentes."""
    init_db()
    with _connect() as conn:
        session = conn.execute(
            """
            SELECT s.id, s.date, s.training_type
            FROM training_sessions s
            WHERE s.id = (SELECT MAX(id) FROM training_sessions)
              AND EXISTS (
                SELECT 1 FROM training_logs l WHERE l.session_id = s.id
            )
              AND EXISTS (
                SELECT 1
                FROM training_logs l
                WHERE l.session_id = s.id AND l.weight IS NULL
            )
            ORDER BY s.id DESC
            LIMIT 1
            """
        ).fetchone()
        if session is None:
            return None

        logs = conn.execute(
            """
            SELECT id, exercise_name, sets, reps, weight, rpe, sort_order
            FROM training_logs
            WHERE session_id = ?
            ORDER BY sort_order, id
            """,
            (session["id"],),
        ).fetchall()

        exercises = []
        for log in logs:
            previous = conn.execute(
                """
                SELECT l.weight, l.rpe, l.reps, s.date
                FROM training_logs l
                JOIN training_sessions s ON s.id = l.session_id
                WHERE l.exercise_name = ?
                  AND l.id < ?
                  AND l.weight IS NOT NULL
                  AND l.weight > 0
                ORDER BY l.id DESC
                LIMIT 1
                """,
                (log["exercise_name"], log["id"]),
            ).fetchone()
            exercises.append(
                {
                    "log_id": log["id"],
                    "name": log["exercise_name"],
                    "sets": log["sets"],
                    "reps": log["reps"],
                    "weight": log["weight"],
                    "rpe": log["rpe"],
                    "sort_order": log["sort_order"],
                    "previous_weight": previous["weight"] if previous else None,
                    "previous_rpe": previous["rpe"] if previous else None,
                    "previous_reps": previous["reps"] if previous else None,
                    "previous_date": previous["date"] if previous else None,
                }
            )

        return {
            "session_id": session["id"],
            "date": session["date"],
            "training_type": session["training_type"],
            "exercises": exercises,
        }


def is_session_incomplete(session_id, log_ids):
    """Valida se os logs pertencem a uma sessao existente e ainda incompleta."""
    if session_id is None or not log_ids:
        return False
    placeholders = ",".join("?" * len(log_ids))
    with _connect() as conn:
        row = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN weight IS NULL THEN 1 ELSE 0 END) AS pending
            FROM training_logs
            WHERE session_id = ? AND id IN ({placeholders})
              AND session_id = (SELECT MAX(id) FROM training_sessions)
            """,
            [session_id, *log_ids],
        ).fetchone()
        return row["total"] == len(log_ids) and row["pending"] > 0


def get_session_summary(session_id):
    """Retorna resumo e comparacoes de uma sessao preenchida."""
    init_db()
    with _connect() as conn:
        session = conn.execute(
            "SELECT id, date, training_type FROM training_sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        if session is None:
            return None

        logs = conn.execute(
            """
            SELECT id, exercise_name, sets, reps, weight, rpe, sort_order
            FROM training_logs
            WHERE session_id = ? AND weight IS NOT NULL AND weight > 0
            ORDER BY sort_order, id
            """,
            (session_id,),
        ).fetchall()
        if not logs:
            return None

        current_names = [row["exercise_name"] for row in logs]
        previous_session = None
        candidates = conn.execute(
            """
            SELECT id, date
            FROM training_sessions
            WHERE id < ?
            ORDER BY id DESC
            """,
            (session_id,),
        ).fetchall()
        for candidate in candidates:
            candidate_logs = conn.execute(
                """
                SELECT exercise_name, sets, reps, weight
                FROM training_logs
                WHERE session_id = ? AND weight IS NOT NULL AND weight > 0
                ORDER BY sort_order, id
                """,
                (candidate["id"],),
            ).fetchall()
            if [row["exercise_name"] for row in candidate_logs] == current_names:
                previous_session = {
                    "id": candidate["id"],
                    "date": candidate["date"],
                    "volume": sum(
                        row["sets"] * row["reps"] * row["weight"]
                        for row in candidate_logs
                    ),
                }
                break

        increases = []
        reductions = []
        consolidations = []
        maintained_rpe9 = []
        records = []
        rpes = []

        for log in logs:
            if log["rpe"] is not None:
                rpes.append(float(log["rpe"]))
            previous = conn.execute(
                """
                SELECT weight, rpe
                FROM training_logs
                WHERE exercise_name = ?
                  AND id < ?
                  AND weight IS NOT NULL
                  AND weight > 0
                ORDER BY id DESC
                LIMIT 1
                """,
                (log["exercise_name"], log["id"]),
            ).fetchone()
            previous_best = conn.execute(
                """
                SELECT
                    MAX(weight) AS max_weight,
                    MAX(sets * reps * weight) AS max_volume
                FROM training_logs
                WHERE exercise_name = ?
                  AND id < ?
                  AND weight IS NOT NULL
                  AND weight > 0
                """,
                (log["exercise_name"], log["id"]),
            ).fetchone()

            current_weight = float(log["weight"])
            current_volume = float(log["sets"] * log["reps"] * log["weight"])
            item = {
                "name": log["exercise_name"],
                "weight": current_weight,
                "rpe": float(log["rpe"]) if log["rpe"] is not None else None,
            }

            if previous:
                previous_weight = float(previous["weight"])
                previous_rpe = (
                    float(previous["rpe"]) if previous["rpe"] is not None else None
                )
                item["previous_weight"] = previous_weight
                item["previous_rpe"] = previous_rpe
                if current_weight > previous_weight:
                    increases.append(item)
                elif current_weight < previous_weight:
                    reductions.append(item)
                elif (
                    previous_rpe is not None
                    and previous_rpe >= 9
                    and item["rpe"] is not None
                    and item["rpe"] <= 8
                ):
                    consolidations.append(item)
                elif item["rpe"] == 9:
                    maintained_rpe9.append(item)

            if previous_best["max_weight"] is not None:
                record_types = []
                if current_weight > float(previous_best["max_weight"]):
                    record_types.append("carga")
                if current_volume > float(previous_best["max_volume"]):
                    record_types.append("volume")
                if record_types:
                    records.append(
                        {
                            "name": log["exercise_name"],
                            "types": record_types,
                            "weight": current_weight,
                        }
                    )

        volume = sum(
            float(log["sets"] * log["reps"] * log["weight"]) for log in logs
        )
        return {
            "session_id": session["id"],
            "date": session["date"],
            "volume": volume,
            "rpe_average": sum(rpes) / len(rpes) if rpes else None,
            "exercise_count": len(logs),
            "previous_session": previous_session,
            "volume_delta": (
                volume - previous_session["volume"] if previous_session else None
            ),
            "increases": increases,
            "reductions": reductions,
            "consolidations": consolidations,
            "maintained_rpe9": maintained_rpe9,
            "records": records,
        }


def import_log_rows(rows):
    """
    Bulk-import historical diary rows. Groups by (date, training_type) into sessions.
    Each row dict: {date, training_type, exercise_name, sets, reps, weight?, rpe?}
    """
    init_db()
    rows_sorted = sorted(rows, key=lambda r: (r["date"], r.get("training_type", "TREINO")))
    with _connect() as conn:
        for key, group in groupby(rows_sorted, key=lambda r: (r["date"], r.get("training_type", "TREINO"))):
            date_iso, ttype = key
            cur = conn.execute(
                "INSERT INTO training_sessions (date, training_type) VALUES (?, ?)",
                (date_iso, ttype),
            )
            session_id = cur.lastrowid
            for idx, row in enumerate(group):
                conn.execute(
                    """
                    INSERT INTO training_logs
                        (session_id, exercise_name, sets, reps, weight, rpe, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id,
                        row["exercise_name"],
                        int(row.get("sets", 0)),
                        int(row.get("reps", 0)),
                        row.get("weight"),
                        row.get("rpe"),
                        idx,
                    ),
                )
        conn.commit()


# --- diet ---

_NUTRIENT_COLS = (
    "protein_g", "carbo_g", "fat_g", "calories",
    "fiber_g", "omega3_g", "potassium_mg", "magnesium_mg", "zinc_mg",
    "vitamin_d_ui", "vitamin_b6_mg",
)

# Nutrients stored per serving_g for unit='g' foods, per 1 unit otherwise.
# consumed = quantity * nutrient / (serving_g if unit='g' else 1)
_NUTRIENT_SELECT = ", ".join(
    f"e.quantity * f.{c} / CASE WHEN f.unit = 'g' THEN f.serving_g ELSE 1.0 END AS {c}"
    for c in _NUTRIENT_COLS
)


def upsert_food(name, unit, serving_g, protein_g=0, carbo_g=0, fat_g=0,
                calories=0, fiber_g=0, omega3_g=0, potassium_mg=0,
                magnesium_mg=0, zinc_mg=0, vitamin_d_ui=0,
                vitamin_b6_mg=0):
    init_db()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO foods
                (name, unit, serving_g, protein_g, carbo_g, fat_g, calories,
                 fiber_g, omega3_g, potassium_mg, magnesium_mg, zinc_mg,
                 vitamin_d_ui, vitamin_b6_mg)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                unit=excluded.unit, serving_g=excluded.serving_g,
                protein_g=excluded.protein_g, carbo_g=excluded.carbo_g,
                fat_g=excluded.fat_g, calories=excluded.calories,
                fiber_g=excluded.fiber_g, omega3_g=excluded.omega3_g,
                potassium_mg=excluded.potassium_mg, magnesium_mg=excluded.magnesium_mg,
                zinc_mg=excluded.zinc_mg, vitamin_d_ui=excluded.vitamin_d_ui,
                vitamin_b6_mg=excluded.vitamin_b6_mg
            """,
            (name, unit, float(serving_g),
             float(protein_g), float(carbo_g), float(fat_g), float(calories),
             float(fiber_g), float(omega3_g), float(potassium_mg),
             float(magnesium_mg), float(zinc_mg), float(vitamin_d_ui),
             float(vitamin_b6_mg)),
        )
        conn.commit()
        row = conn.execute("SELECT id FROM foods WHERE name=?", (name,)).fetchone()
        return row[0]


def get_food_by_name(name):
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM foods WHERE name=?", (name,)).fetchone()
        return dict(row) if row else None


def list_foods():
    init_db()
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM foods ORDER BY name ASC").fetchall()
        return [dict(r) for r in rows]


def set_diet_targets(protein_g=None, carbo_g=None, fat_g=None, calories=None,
                     fiber_g=None, omega3_g=None, potassium_mg=None,
                     magnesium_mg=None, zinc_mg=None, vitamin_d_ui=None,
                     vitamin_b6_mg=None):
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM diet_targets")
        cur = conn.execute(
            """
            INSERT INTO diet_targets
                (protein_g, carbo_g, fat_g, calories, fiber_g, omega3_g,
                 potassium_mg, magnesium_mg, zinc_mg, vitamin_d_ui, vitamin_b6_mg)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (protein_g, carbo_g, fat_g, calories, fiber_g, omega3_g,
             potassium_mg, magnesium_mg, zinc_mg, vitamin_d_ui, vitamin_b6_mg),
        )
        conn.commit()
        return cur.lastrowid


def get_diet_targets():
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM diet_targets LIMIT 1").fetchone()
        return dict(row) if row else None


def add_diet_entry(meal, food_id, quantity, sort_order=0):
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO diet_entries (meal, food_id, quantity, sort_order) VALUES (?, ?, ?, ?)",
            (meal, food_id, float(quantity), sort_order),
        )
        conn.commit()
        return cur.lastrowid


def list_diet_entries():
    """Return diet entries with per-entry computed nutrients."""
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            f"""
            SELECT e.id, e.meal, f.name, e.quantity, f.unit, f.serving_g,
                   {_NUTRIENT_SELECT}
            FROM diet_entries e
            JOIN foods f ON f.id = e.food_id
            ORDER BY e.sort_order ASC
            """,
        ).fetchall()
        return [dict(r) for r in rows]


def get_diet_totals():
    """Return summed nutrients across all diet_entries + current targets."""
    init_db()
    with _connect() as conn:
        sums = conn.execute(
            """
            SELECT {}
            FROM diet_entries e
            JOIN foods f ON f.id = e.food_id
            """.format(", ".join(
                f"SUM(e.quantity * f.{c} / CASE WHEN f.unit = 'g' THEN f.serving_g ELSE 1.0 END) AS {c}"
                for c in _NUTRIENT_COLS
            )),
        ).fetchone()
        targets_row = conn.execute("SELECT * FROM diet_targets LIMIT 1").fetchone()
        return {
            "totals": dict(sums),
            "targets": dict(targets_row) if targets_row else None,
        }
