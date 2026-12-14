import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration

from core.config import settings


def init_sentry():
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        integrations=[CeleryIntegration()],
        # To customize collected data (user info, request bodies, AI inputs/outputs),
        # see https://docs.sentry.io/platforms/python/data-management/data-collected/
        # data_collection={"user_info": False},
        # Set traces_sample_rate to 1.0 to capture 100%
        # of transactions for tracing.
        traces_sample_rate=1.0,
        # Set profile_session_sample_rate to 1.0 to profile 100%
        # of profile sessions.
        profile_session_sample_rate=1.0,
        # Set profile_lifecycle to "trace" to automatically
        # run the profiler on when there is an active transaction
        profile_lifecycle="trace",
        max_breadcrumbs=20,
        include_local_variables=False,
        send_default_pii=False #Avoid enabling default personal-data collection

    )