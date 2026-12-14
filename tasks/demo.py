from core.celery_app import celery_app


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def demo_test(self, email: str):
    print("test task run")
    return {"messge": f"Task running successfully from celery {email}"}