"""Initial migration for notification service

Revision ID: 001_initial
Revises: 
Create Date: 2024-07-23 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create notification_templates table
    op.create_table('notification_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('template_key', sa.String(length=100), nullable=False),
        sa.Column('template_name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('channel', sa.String(length=20), nullable=False),
        sa.Column('subject_template', sa.String(length=500), nullable=True),
        sa.Column('body_template', sa.Text(), nullable=False),
        sa.Column('required_variables', sa.JSON(), nullable=True),
        sa.Column('optional_variables', sa.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('category', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notification_templates_id', 'notification_templates', ['id'], unique=False)
    op.create_index('ix_notification_templates_template_key', 'notification_templates', ['template_key'], unique=True)

    # Create notification_preferences table
    op.create_table('notification_preferences',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('email_enabled', sa.Boolean(), nullable=False, default=True),
        sa.Column('sms_enabled', sa.Boolean(), nullable=False, default=False),
        sa.Column('push_enabled', sa.Boolean(), nullable=False, default=True),
        sa.Column('transaction_alerts', sa.Boolean(), nullable=False, default=True),
        sa.Column('payout_alerts', sa.Boolean(), nullable=False, default=True),
        sa.Column('security_alerts', sa.Boolean(), nullable=False, default=True),
        sa.Column('rate_change_alerts', sa.Boolean(), nullable=False, default=False),
        sa.Column('limit_alerts', sa.Boolean(), nullable=False, default=True),
        sa.Column('marketing_emails', sa.Boolean(), nullable=False, default=False),
        sa.Column('email_address', sa.String(length=255), nullable=True),
        sa.Column('phone_number', sa.String(length=20), nullable=True),
        sa.Column('push_token', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notification_preferences_id', 'notification_preferences', ['id'], unique=False)
    op.create_index('ix_notification_preferences_user_id', 'notification_preferences', ['user_id'], unique=True)

    # Create notification_records table
    op.create_table('notification_records',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('notification_type', sa.String(length=50), nullable=False),
        sa.Column('channel', sa.String(length=20), nullable=False),
        sa.Column('recipient', sa.String(length=255), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=True),
        sa.Column('message_body', sa.Text(), nullable=False),
        sa.Column('template_id', sa.Integer(), nullable=True),
        sa.Column('template_data', sa.JSON(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, default='PENDING'),
        sa.Column('provider_message_id', sa.String(length=255), nullable=True),
        sa.Column('provider_response', sa.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=True, default=0),
        sa.Column('max_retries', sa.Integer(), nullable=True, default=3),
        sa.Column('next_retry_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notification_records_id', 'notification_records', ['id'], unique=False)
    op.create_index('ix_notification_records_user_id', 'notification_records', ['user_id'], unique=False)
    op.create_index('ix_notification_records_notification_type', 'notification_records', ['notification_type'], unique=False)
    op.create_index('ix_notification_records_status', 'notification_records', ['status'], unique=False)

    # Create notification_queue table
    op.create_table('notification_queue',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('notification_type', sa.String(length=50), nullable=False),
        sa.Column('priority', sa.Enum('LOW', 'NORMAL', 'HIGH', 'URGENT', name='priority'), nullable=False, default='NORMAL'),
        sa.Column('status', sa.Enum('QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED', name='queuestatus'), nullable=False, default='QUEUED'),
        sa.Column('channel', sa.String(length=20), nullable=False),
        sa.Column('recipient', sa.String(length=255), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=True),
        sa.Column('message_body', sa.Text(), nullable=True),
        sa.Column('template_key', sa.String(length=100), nullable=True),
        sa.Column('template_data', sa.JSON(), nullable=True),
        sa.Column('processing_attempts', sa.Integer(), nullable=True, default=0),
        sa.Column('max_processing_attempts', sa.Integer(), nullable=True, default=3),
        sa.Column('last_attempt_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('scheduled_for', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notification_queue_id', 'notification_queue', ['id'], unique=False)
    op.create_index('ix_notification_queue_user_id', 'notification_queue', ['user_id'], unique=False)
    op.create_index('ix_notification_queue_notification_type', 'notification_queue', ['notification_type'], unique=False)
    op.create_index('ix_notification_queue_priority', 'notification_queue', ['priority'], unique=False)
    op.create_index('ix_notification_queue_status', 'notification_queue', ['status'], unique=False)


def downgrade() -> None:
    op.drop_table('notification_queue')
    op.drop_table('notification_records')
    op.drop_table('notification_preferences')
    op.drop_table('notification_templates')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS priority')
    op.execute('DROP TYPE IF EXISTS queuestatus')
