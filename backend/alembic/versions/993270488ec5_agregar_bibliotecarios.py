"""agregar bibliotecarios

Revision ID: 993270488ec5
Revises: 5f1e4343b6b4
Create Date: 2026-12-08 19:51:46.212635

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '993270488ec5'
down_revision: Union[str, Sequence[str], None] = '5f1e4343b6b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Cuentas de quienes administran el catálogo (login con JWT).
    op.create_table('bibliotecarios',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=100), nullable=False),
    sa.Column('turno', sa.String(length=20), nullable=False),
    sa.Column('correo', sa.String(length=120), nullable=False),
    sa.Column('contrasena_hash', sa.String(length=80), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('correo')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('bibliotecarios')
