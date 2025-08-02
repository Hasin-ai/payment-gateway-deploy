from .email_channel import EmailChannel
from .webhook_channel import WebhookChannel
from .push_channel import PushChannel
from .sms_channel import SMSChannel

channel_map = {
    "email": EmailChannel,
    "webhook": WebhookChannel,
    "push": PushChannel,
    "sms": SMSChannel,
}