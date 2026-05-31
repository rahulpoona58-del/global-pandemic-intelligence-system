"""initial_schema

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2026-05-30 22:50:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic
revision: str = '0001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Users Table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=True),
        sa.Column('role', sa.String(length=50), nullable=False, server_default='operator'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_created_at'), 'users', ['created_at'], unique=False)
    op.create_index(op.f('ix_users_updated_at'), 'users', ['updated_at'], unique=False)

    # 2. Countries Table
    op.create_table(
        'countries',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('code', sa.String(length=3), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('population', sa.BigInteger(), nullable=False),
        sa.Column('region', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_countries_id'), 'countries', ['id'], unique=False)
    op.create_index(op.f('ix_countries_code'), 'countries', ['code'], unique=True)
    op.create_index(op.f('ix_countries_name'), 'countries', ['name'], unique=True)
    op.create_index(op.f('ix_countries_created_at'), 'countries', ['created_at'], unique=False)
    op.create_index(op.f('ix_countries_updated_at'), 'countries', ['updated_at'], unique=False)

    # 3. Pandemic Metrics Table
    op.create_table(
        'pandemic_metrics',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('country_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('active_cases', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('cumulative_cases', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('cumulative_deaths', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('daily_new_cases', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('daily_new_deaths', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('recovered_cases', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('transmission_rate', sa.Float(), nullable=True),
        sa.Column('threat_level', sa.String(length=20), nullable=False, server_default='LOW'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('country_id', 'date', name='uq_pandemic_metric_country_date')
    )
    op.create_index(op.f('ix_pandemic_metrics_id'), 'pandemic_metrics', ['id'], unique=False)
    op.create_index(op.f('ix_pandemic_metrics_country_id'), 'pandemic_metrics', ['country_id'], unique=False)
    op.create_index(op.f('ix_pandemic_metrics_date'), 'pandemic_metrics', ['date'], unique=False)
    op.create_index(op.f('ix_pandemic_metrics_threat_level'), 'pandemic_metrics', ['threat_level'], unique=False)
    op.create_index(op.f('ix_pandemic_metrics_created_at'), 'pandemic_metrics', ['created_at'], unique=False)
    op.create_index(op.f('ix_pandemic_metrics_updated_at'), 'pandemic_metrics', ['updated_at'], unique=False)

    # 4. Vaccination Metrics Table
    op.create_table(
        'vaccination_metrics',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('country_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('doses_administered', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('people_vaccinated', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('people_fully_vaccinated', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('population_vaccinated_pct', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('projected_herd_immunity_date', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('country_id', 'date', name='uq_vaccination_metric_country_date')
    )
    op.create_index(op.f('ix_vaccination_metrics_id'), 'vaccination_metrics', ['id'], unique=False)
    op.create_index(op.f('ix_vaccination_metrics_country_id'), 'vaccination_metrics', ['country_id'], unique=False)
    op.create_index(op.f('ix_vaccination_metrics_date'), 'vaccination_metrics', ['date'], unique=False)
    op.create_index(op.f('ix_vaccination_metrics_created_at'), 'vaccination_metrics', ['created_at'], unique=False)
    op.create_index(op.f('ix_vaccination_metrics_updated_at'), 'vaccination_metrics', ['updated_at'], unique=False)

    # 5. Healthcare Capacities Table
    op.create_table(
        'healthcare_capacities',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('country_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('total_icu_beds', sa.Integer(), nullable=False),
        sa.Column('occupied_icu_beds', sa.Integer(), nullable=False),
        sa.Column('ventilator_utilization_rate', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('ppe_supply_days', sa.Integer(), nullable=True),
        sa.Column('healthcare_workers_infected', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('hospital_stress_index', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('country_id', 'date', name='uq_healthcare_capacity_country_date')
    )
    op.create_index(op.f('ix_healthcare_capacities_id'), 'healthcare_capacities', ['id'], unique=False)
    op.create_index(op.f('ix_healthcare_capacities_country_id'), 'healthcare_capacities', ['country_id'], unique=False)
    op.create_index(op.f('ix_healthcare_capacities_date'), 'healthcare_capacities', ['date'], unique=False)
    op.create_index(op.f('ix_healthcare_capacities_created_at'), 'healthcare_capacities', ['created_at'], unique=False)
    op.create_index(op.f('ix_healthcare_capacities_updated_at'), 'healthcare_capacities', ['updated_at'], unique=False)

    # 6. Forecasts Table
    op.create_table(
        'forecasts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('country_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('forecast_date', sa.Date(), nullable=False),
        sa.Column('target_date', sa.Date(), nullable=False),
        sa.Column('predicted_cases', sa.Integer(), nullable=False),
        sa.Column('predicted_deaths', sa.Integer(), nullable=True),
        sa.Column('confidence_interval_lower', sa.Integer(), nullable=False),
        sa.Column('confidence_interval_upper', sa.Integer(), nullable=False),
        sa.Column('model_name', sa.String(length=50), nullable=False),
        sa.Column('trend_explanation', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('country_id', 'forecast_date', 'target_date', 'model_name', name='uq_forecast_country_run_target_model')
    )
    op.create_index(op.f('ix_forecasts_id'), 'forecasts', ['id'], unique=False)
    op.create_index(op.f('ix_forecasts_country_id'), 'forecasts', ['country_id'], unique=False)
    op.create_index(op.f('ix_forecasts_forecast_date'), 'forecasts', ['forecast_date'], unique=False)
    op.create_index(op.f('ix_forecasts_target_date'), 'forecasts', ['target_date'], unique=False)
    op.create_index(op.f('ix_forecasts_created_at'), 'forecasts', ['created_at'], unique=False)
    op.create_index(op.f('ix_forecasts_updated_at'), 'forecasts', ['updated_at'], unique=False)

    # 7. Alerts Table
    op.create_table(
        'alerts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('country_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False, server_default='INFO'),
        sa.Column('title', sa.String(length=150), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_resolved', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_alerts_id'), 'alerts', ['id'], unique=False)
    op.create_index(op.f('ix_alerts_country_id'), 'alerts', ['country_id'], unique=False)
    op.create_index(op.f('ix_alerts_type'), 'alerts', ['type'], unique=False)
    op.create_index(op.f('ix_alerts_severity'), 'alerts', ['severity'], unique=False)
    op.create_index(op.f('ix_alerts_timestamp'), 'alerts', ['timestamp'], unique=False)
    op.create_index(op.f('ix_alerts_created_at'), 'alerts', ['created_at'], unique=False)
    op.create_index(op.f('ix_alerts_updated_at'), 'alerts', ['updated_at'], unique=False)

    # 8. Mutations Table
    op.create_table(
        'mutations',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('country_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('variant_name', sa.String(length=50), nullable=False),
        sa.Column('lineage', sa.String(length=50), nullable=False),
        sa.Column('first_detected_date', sa.Date(), nullable=False),
        sa.Column('transmission_increase_pct', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('immune_evasion_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('severity_multiplier', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mutations_id'), 'mutations', ['id'], unique=False)
    op.create_index(op.f('ix_mutations_country_id'), 'mutations', ['country_id'], unique=False)
    op.create_index(op.f('ix_mutations_variant_name'), 'mutations', ['variant_name'], unique=False)
    op.create_index(op.f('ix_mutations_lineage'), 'mutations', ['lineage'], unique=False)
    op.create_index(op.f('ix_mutations_created_at'), 'mutations', ['created_at'], unique=False)
    op.create_index(op.f('ix_mutations_updated_at'), 'mutations', ['updated_at'], unique=False)

    # 9. Risk Assessments Table
    op.create_table(
        'risk_assessments',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('country_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('overall_risk_score', sa.Float(), nullable=False),
        sa.Column('travel_risk_score', sa.Float(), nullable=False),
        sa.Column('healthcare_strain_score', sa.Float(), nullable=False),
        sa.Column('transmission_index', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('country_id', 'date', name='uq_risk_assessment_country_date')
    )
    op.create_index(op.f('ix_risk_assessments_id'), 'risk_assessments', ['id'], unique=False)
    op.create_index(op.f('ix_risk_assessments_country_id'), 'risk_assessments', ['country_id'], unique=False)
    op.create_index(op.f('ix_risk_assessments_date'), 'risk_assessments', ['date'], unique=False)
    op.create_index(op.f('ix_risk_assessments_created_at'), 'risk_assessments', ['created_at'], unique=False)
    op.create_index(op.f('ix_risk_assessments_updated_at'), 'risk_assessments', ['updated_at'], unique=False)


def downgrade() -> None:
    # Drop indices and tables in reverse dependency order
    op.drop_table('risk_assessments')
    op.drop_table('mutations')
    op.drop_table('alerts')
    op.drop_table('forecasts')
    op.drop_table('healthcare_capacities')
    op.drop_table('vaccination_metrics')
    op.drop_table('pandemic_metrics')
    op.drop_table('countries')
    op.drop_table('users')
