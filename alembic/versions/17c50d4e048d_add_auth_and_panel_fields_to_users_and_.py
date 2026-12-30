"""add auth and panel fields to users and departments

Revision ID: 17c50d4e048d
Revises: 1580991b8a9d
Create Date: 2026-12-30 17:49:50.650232

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '17c50d4e048d'
down_revision: Union[str, None] = '1580991b8a9d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ۱. افزودن ستون وضعیت فعال بودن به دپارتمان‌ها
    op.add_column(
        'departments',
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    )

    # ۲. افزودن identifier و full_name ابتدا به‌صورت nullable=True برای جلوگیری از خطا روی رکوردهای قبلی
    op.add_column('users', sa.Column('identifier', sa.String(length=32), nullable=True))
    op.add_column('users', sa.Column('full_name', sa.String(length=100), nullable=True))
    op.add_column(
        'users',
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    )
    op.add_column(
        'users',
        sa.Column('coordinates_queue', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    )

    # ۳. مقداردهی ایمن و یکتا برای کاربران از قبل موجود در دیتابیس
    # - اگر تنها یک ادمین قدیمی وجود دارد (id کوچک‌ترین ادمین)، کد استاندارد 90001 می‌گیرد
    # - سایر کاربران قدیمی بر اساس نقش و id مقدار یکتا می‌گیرند تا ایندکس unique خطا ندهد
    op.execute(
        """
        WITH first_admin AS (
            SELECT id FROM users WHERE role = 'admin' ORDER BY id ASC LIMIT 1
        )
        UPDATE users
        SET
            identifier = CASE
                WHEN id IN (SELECT id FROM first_admin)
                     AND NOT EXISTS (SELECT 1 FROM users WHERE identifier = '90001')
                    THEN '90001'
                WHEN role = 'admin' THEN '9' || LPAD(id::text, 4, '0')
                WHEN role = 'staff' THEN '8' || LPAD(id::text, 4, '0')
                ELSE '1404' || LPAD(id::text, 4, '0')
            END,
            full_name = COALESCE(
                NULLIF(TRIM(full_name), ''),
                CASE
                    WHEN role = 'admin' THEN 'مدیر سامانه'
                    ELSE SPLIT_PART(COALESCE(email, 'user_' || id::text), '@', 1)
                END
            )
        WHERE identifier IS NULL OR full_name IS NULL;
        """
    )

    # ۴. اجباری کردن (NOT NULL) ستون‌ها پس از پر شدن داده‌های قبلی
    op.alter_column('users', 'identifier', existing_type=sa.String(length=32), nullable=False)
    op.alter_column('users', 'full_name', existing_type=sa.String(length=100), nullable=False)

    # ۵. اختیاری کردن ایمیل و ساخت ایندکس یکتا روی identifier
    op.alter_column(
        'users',
        'email',
        existing_type=sa.VARCHAR(length=255),
        nullable=True,
    )
    op.create_index(op.f('ix_users_identifier'), 'users', ['identifier'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_users_identifier'), table_name='users')

    # پر کردن ایمیل‌های NULL احتمالی قبل از بازگرداندن محدودیت NOT NULL
    op.execute(
        """
        UPDATE users
        SET email = identifier || '@legacy.uniticket.local'
        WHERE email IS NULL;
        """
    )
    op.alter_column(
        'users',
        'email',
        existing_type=sa.VARCHAR(length=255),
        nullable=False,
    )
    op.drop_column('users', 'coordinates_queue')
    op.drop_column('users', 'is_active')
    op.drop_column('users', 'full_name')
    op.drop_column('users', 'identifier')
    op.drop_column('departments', 'is_active')
