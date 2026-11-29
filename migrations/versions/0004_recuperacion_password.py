
"""Persistencia de tokens de recuperación de contraseña."""

from alembic import op
import sqlalchemy as sa


revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "recuperaciones_password",
        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "usuario_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "token_hash",
            sa.String(64),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "version_tokens",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "expira_en",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "consumida_en",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "expira_en > creada_en",
            name="ck_recuperacion_expiracion",
        ),
    )

    op.create_index(
        "ix_recuperaciones_password_usuario_id",
        "recuperaciones_password",
        ["usuario_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_recuperaciones_password_usuario_id",
        table_name="recuperaciones_password",
    )

    op.drop_table("recuperaciones_password")
