from core.tools.provider.builtin.tourkit.tools.create_ticket import CreateTicketTool
from core.tools.provider.builtin_tool_provider import BuiltinToolProviderController


class TourKitProvider(BuiltinToolProviderController):
    def _validate_credentials(self, credentials: dict) -> None:
        CreateTicketTool()
        pass