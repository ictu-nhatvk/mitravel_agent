from core.app.entities.app_invoke_entities import AgentChatAppGenerateEntity, ChatAppGenerateEntity
from events.message_event import message_was_created
from services.tenant_usage_service import TenantUsageService

@message_was_created.connect
def handle(sender, **kwargs):
    message = sender
    application_generate_entity = kwargs.get('application_generate_entity')

    # Chỉ xử lý cho Chat và Agent Chat apps
    if not isinstance(application_generate_entity, ChatAppGenerateEntity | AgentChatAppGenerateEntity):
        return
    
    tenant_id = application_generate_entity.app_config.tenant_id
    
    # Tính tổng tokens đã sử dụng (input tokens + output tokens)
    total_tokens = message.message_tokens + message.answer_tokens
    
    # Cập nhật usage: tăng message count lên 1 và token count
    TenantUsageService.increment_usage(
        tenant_id=tenant_id,
        message_amount=1,
        token_amount=total_tokens
    )

