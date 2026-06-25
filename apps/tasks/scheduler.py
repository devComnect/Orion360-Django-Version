import logging
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)

_scheduler = BackgroundScheduler(timezone="America/Sao_Paulo")


def get_scheduler() -> BackgroundScheduler:
    return _scheduler


def start():
    from apps.tasks.jobs import deskmanager as dm
    from apps.tasks.jobs import delgrande as dg

    jobs = [
        ("job_importar_chamados",           dm.importar_chamados,                   5),
        ("job_importar_psatisfacao",         dm.importar_pesquisa_satisfacao,         5),
        ("job_importar_fcr_reabertos",       dm.importar_relatorio_colaboradores,     5),
        ("job_detalhes_chamadas",            dg.importar_detalhes_chamadas,           10),
        ("job_performance_colaboradores",    dg.importar_performance_colaboradores,   15),
        ("job_eventos_atendentes",           dg.importar_eventos_atendentes,          17),
        ("job_registro_chamadas",            dg.importar_registro_chamadas,           18),
        ("job_desempenho_vyrtos",            dg.importar_desempenho_vyrtos,           19),
    ]

    for job_id, func, minutes in jobs:
        _scheduler.add_job(
            func=func,
            trigger="interval",
            minutes=minutes,
            id=job_id,
            replace_existing=True,
            misfire_grace_time=60,
        )
        logger.info("Job agendado: %s (a cada %d min)", job_id, minutes)

    _scheduler.start()
    logger.info("Scheduler iniciado.")