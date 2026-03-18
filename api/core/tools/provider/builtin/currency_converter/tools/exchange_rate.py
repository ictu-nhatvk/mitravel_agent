from typing import Any, Union, ClassVar
import httpx
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.tool.builtin_tool import BuiltinTool

class ExchangeRateTool(BuiltinTool):
    """
    Tool for converting currencies using Binance (Crypto) & Open Exchange Rates (Fiat).
    Strategy: Unified USD Bridge (1 USDT = 1 USDC = 1 USD).
    """
    
    # Các đồng coin được coi là 1 USD (Bỏ qua chênh lệch nhỏ)
    STABLE_COINS: ClassVar[set[str]] = {'USDT', 'USDC', 'BUSD', 'DAI'}

    def _invoke(
        self,
        user_id: str,
        tool_parameters: dict[str, Any],
    ) -> Union[ToolInvokeMessage, list[ToolInvokeMessage]]:
        
        # 1. Parse Input
        from_curr = tool_parameters.get('from_currency', '').strip().upper()
        to_curr = tool_parameters.get('to_currency', '').strip().upper()
        amount_val = tool_parameters.get('amount', 1)
        spread_val = tool_parameters.get('spread', 0)

        if not from_curr or not to_curr:
            return self.create_text_message("Error: 'from_currency' and 'to_currency' are required.")

        try:
            amount = float(amount_val)
            spread = float(spread_val)
        except (ValueError, TypeError):
            return self.create_text_message(f"Error: Invalid amount '{amount_val}' or spread '{spread_val}'.")

        try:

            # Local cache to prevent double-fetching Fiat API in the same request (e.g. EUR -> VND)
            fiat_rates = None

            # Helper function nội bộ để lấy giá USD của 1 đơn vị tiền tệ
            def get_usd_price(currency: str) -> float:
                nonlocal fiat_rates
                
                # CASE 1: Là USD hoặc Stablecoin (Bỏ qua chênh lệch)
                if currency == 'USD' or currency in self.STABLE_COINS:
                    return 1.0
                
                # CASE 2: Thử lấy giá từ Binance (Giả định là Crypto)
                try:
                    ticker = f"{currency}USDT"
                    return self._get_binance_price(ticker)
                except httpx.HTTPError:
                    pass
                
                # CASE 3: Không phải Crypto, coi là Fiat -> Check Open Exchange Rates
                if fiat_rates is None:
                    fiat_rates = self._get_fiat_rates() # Fetch once per request
                
                if currency in fiat_rates:
                    rate = fiat_rates[currency]
                    if rate == 0: raise ValueError(f"Rate for {currency} is zero.")
                    return 1.0 / rate # Quy đổi 1 Unit -> USD

                # CASE 4: Không tìm thấy ở đâu cả
                raise ValueError(f"Currency '{currency}' is not supported via Binance or Fiat list.")

            # --- THỰC HIỆN TÍNH TOÁN ---
            price_from = get_usd_price(from_curr)
            price_to = get_usd_price(to_curr)

            if price_to == 0: raise ValueError("Target price is zero.")

            unit_rate = price_from / price_to
            total_value = amount * unit_rate

            # Apply spread
            if spread != 0:
                total_value = total_value * (1 + spread / 100)

            # Calculate effective rate for display (confidentiality: don't reveal spread)
            effective_unit_rate = total_value / amount

            msg = f"{self._format_number(amount)} {from_curr} = {self._format_number(total_value)} {to_curr}\n"
            msg += f"(Rate: 1 {from_curr} ≈ {self._format_number(effective_unit_rate)} {to_curr})"

            return self.create_text_message(msg)

        except Exception as e:
            return self.create_text_message(f"Conversion Error: {str(e)}")

    def _get_fiat_rates(self) -> dict[str, float]:
        """Fetch from Open Exchange Rates (No Key, V6)"""
        url = "https://open.er-api.com/v6/latest/USD"
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.json().get('rates', {})

    def _get_binance_price(self, symbol: str) -> float:
        """Fetch from Binance Public API"""
        url = "https://api.binance.com/api/v3/ticker/price"
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(url, params={'symbol': symbol})
            resp.raise_for_status()
            return float(resp.json()['price'])

    def _format_number(self, num: float) -> str:
        if num == 0: return "0"
        if num > 100: return f"{num:,.2f}" # Số lớn chỉ cần 2 số lẻ
        if num < 0.0001: return f"{num:.8f}" # Crypto nhỏ (SHIB) cần nhiều số lẻ
        return f"{num:,.4f}"