"""Un permiso de recuperación vigente por cuenta."""

from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("usuarios") as batch:
        batch.add_column(sa.Column("recuperacion_jti", sa.String(36)))
        batch.add_column(
            sa.Column("recuperacion_solicitada", sa.DateTime(timezone=True))
        )


def downgrade():
    with op.batch_alter_table("usuarios") as batch:
        batch.drop_column("recuperacion_solicitada")
        batch.drop_column("recuperacion_jti")
