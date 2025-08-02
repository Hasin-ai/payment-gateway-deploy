import os
import logging
from typing import Dict

logger = logging.getLogger(__name__)

class TemplateManager:
    def __init__(self, template_dir: str):
        self.template_dir = template_dir

    def render_template(self, template_name: str, data: Dict[str, str]) -> str:
        template_path = os.path.join(self.template_dir, template_name)
        try:
            with open(template_path, "r") as f:
                template_content = f.read()
            
            for key, value in data.items():
                template_content = template_content.replace(f"{{{{{key}}}}}", str(value))
            
            return template_content
        except FileNotFoundError:
            logger.error(f"Template not found: {template_path}")
            raise
        except Exception as e:
            logger.error(f"Error rendering template {template_name}: {e}")
            raise