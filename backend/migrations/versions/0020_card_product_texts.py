"""card products get a page of their own in every site language: name, where it works, intro, selling points, full
description, how to redeem, notes, questions and answers, search title and description per language
(card_product_texts); the Chinese and English texts the products had are copied in

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-05 16:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0020'
down_revision = '0019'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('card_products', sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True))
    op.execute('UPDATE card_products SET updated_at = created_at')
    op.create_table(
        'card_product_texts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('product_id', sa.Integer(), sa.ForeignKey('card_products.id', ondelete='CASCADE'), nullable=False),
        sa.Column('lang', sa.String(length=8), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=True),
        sa.Column('region', sa.String(length=80), nullable=True),
        sa.Column('intro', sa.Text(), nullable=True),
        sa.Column('highlights', sa.Text(), nullable=True),
        sa.Column('body', sa.Text(), nullable=True),
        sa.Column('howto', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('faq', sa.Text(), nullable=True),
        sa.Column('seo_title', sa.String(length=120), nullable=True),
        sa.Column('seo_desc', sa.String(length=300), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('product_id', 'lang'),
    )
    op.create_index('ix_card_product_texts_product_id', 'card_product_texts', ['product_id'])
    op.execute("INSERT INTO card_product_texts (product_id, lang, name, region, intro, howto) "
               "SELECT id, 'zh-CN', name, region, intro, howto FROM card_products")
    op.execute("INSERT INTO card_product_texts (product_id, lang, name, region, intro, howto) "
               "SELECT id, 'en', name_en, region_en, intro_en, howto_en FROM card_products")


def downgrade():
    op.drop_index('ix_card_product_texts_product_id', 'card_product_texts')
    op.drop_table('card_product_texts')
    op.drop_column('card_products', 'updated_at')
