import time

import click

import app
from extensions.ext_database import db
from models.account import TenantQuota

@app.celery.task(queue='quota')
def refresh_quota():
    click.echo(click.style('Start refreshing tenant quotas.', fg='green'))
    start_at = time.perf_counter()

    tenant_quotas: list[TenantQuota] = db.session.query(TenantQuota).all()
    success_count = 0
    error_count = 0

    for tenant_quota in tenant_quotas:
        try:
            # Reset về giới hạn tháng, nhưng giữ nguyên nếu remaining > max
            if tenant_quota.max_messages_per_month is not None:
                if tenant_quota.remaining_messages < tenant_quota.max_messages_per_month:
                    tenant_quota.remaining_messages = tenant_quota.max_messages_per_month
            
            if tenant_quota.max_tokens_per_month is not None:
                if tenant_quota.remaining_tokens < tenant_quota.max_tokens_per_month:
                    tenant_quota.remaining_tokens = tenant_quota.max_tokens_per_month

            db.session.add(tenant_quota)
            success_count += 1
        except Exception as e:
            error_count += 1
            click.echo(click.style(f'Error refreshing quota for tenant {tenant_quota.tenant_id}: {e}', fg='red'))

    try:
        db.session.commit()
        click.echo(click.style(f'Successfully refreshed {success_count} tenant quotas.', fg='green'))
        if error_count > 0:
            click.echo(click.style(f'Failed to refresh {error_count} tenant quotas.', fg='red'))
    except Exception as e:
        db.session.rollback()
        click.echo(click.style(f'Error committing quota refresh: {e}', fg='red'))

    end_at = time.perf_counter()
    click.echo(click.style('Finished refreshing tenant quotas. Latency: {:.2f}s'.format(end_at - start_at), fg='green'))
