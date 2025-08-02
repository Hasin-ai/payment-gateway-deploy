import asyncio
import logging
from app.core.queue import queue
from app.channels import channel_map
from app.core.templating import TemplateManager
from app.core.config import settings

logger = logging.getLogger(__name__)
template_manager = TemplateManager(template_dir=settings.templates.path)

async def process_notifications():
    while True:
        job = await queue.get()
        if job:
            notification = job["notification"]
            channel_name = notification["channel"]
            
            if channel_name in channel_map:
                channel = channel_map[channel_name]()
                attempts = 0
                while attempts < settings.retry.attempts:
                    try:
                        message = template_manager.render_template(
                            f"{channel_name}/{notification['templateId']}.txt",
                            notification["data"]
                        )
                        await channel.send(notification["recipient"], {"message": message})
                        logger.info(f"Job {job['job_id']} processed successfully.")
                        break
                    except Exception as e:
                        attempts += 1
                        logger.error(f"Failed to process job {job['job_id']} (attempt {attempts}): {e}")
                        if attempts < settings.retry.attempts:
                            wait_time = settings.retry.backoff_factor * (2 ** (attempts - 1))
                            logger.info(f"Retrying job {job['job_id']} in {wait_time} seconds...")
                            await asyncio.sleep(wait_time)
                        else:
                            logger.error(f"Job {job['job_id']} failed after {settings.retry.attempts} attempts.")
            else:
                logger.error(f"Invalid channel: {channel_name}")
        else:
            await asyncio.sleep(1)