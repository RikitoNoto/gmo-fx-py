import importlib
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from gmo_fx.api.order import OrderApi
from gmo_fx.api.response import Response
from gmo_fx.api.ticker import TickerResponse
from gmo_fx.errors import ApiError
from tests.api_test_base import ApiTestBase

TIMESTAMPS = [
    ("2026-12-30T05:00:37Z", datetime(2026, 12, 30, 5, 0, 37)),
    ("2026-12-30T05:00:37.000Z", datetime(2026, 12, 30, 5, 0, 37)),
    ("2026-12-30T05:00:37.012Z", datetime(2026, 12, 30, 5, 0, 37, 12000)),
]

# (モジュール, 応答クラス, 結果の属性, そのAPIで有効な項目の値)
RESPONSES = [
    ("active_orders", "ActiveOrdersResponse", "active_orders", {"status": "ORDERED"}),
    (
        "change_ifd_order",
        "ChangeIfdOrderResponse",
        "orders",
        {"orderType": "IFD"},
    ),
    (
        "change_ifo_order",
        "ChangeIfoOrderResponse",
        "orders",
        {"orderType": "IFDOCO"},
    ),
    ("change_oco_order", "ChangeOcoOrderResponse", "orders", {"orderType": "OCO"}),
    ("change_order", "ChangeOrderResponse", "orders", {}),
    ("close_order", "CloseOrderResponse", "close_orders", {}),
    ("executions", "ExecutionsResponse", "executions", {}),
    ("ifd_order", "IFDOrderResponse", "ifd_orders", {"orderType": "IFD"}),
    ("ifo_order", "IfoOrderResponse", "ifo_orders", {"orderType": "IFDOCO"}),
    ("latest_executions", "LatestExecutionsResponse", "executions", {}),
    ("open_positions", "OpenPositionsResponse", "open_positions", {}),
    ("order", "OrderResponse", "orders", {}),
    ("orders", "OrdersResponse", "orders", {}),
    (
        "speed_order",
        "SpeedOrderResponse",
        "speed_orders",
        {"executionType": "MARKET"},
    ),
]
# dataが{"list": [...]}で返るAPI。
LIST_MODULES = {
    "active_orders",
    "executions",
    "latest_executions",
    "open_positions",
    "orders",
}


def create_item(timestamp: str) -> dict:
    """どの応答クラスでも読めるように、各APIの項目を合わせたデータ。"""
    return {
        "rootOrderId": 1,
        "clientOrderId": "abc123",
        "orderId": 1,
        "executionId": 1,
        "positionId": 1,
        "symbol": "USD_JPY",
        "side": "BUY",
        "orderType": "NORMAL",
        "executionType": "LIMIT",
        "settleType": "OPEN",
        "size": "100",
        "orderedSize": "0",
        "price": "130.5",
        "amount": "0",
        "lossGain": "0",
        "totalSwap": "0",
        "settledSwap": "0",
        "fee": "0",
        "status": "EXECUTED",
        "expiry": "20220113",
        "timestamp": timestamp,
    }


@pytest.mark.parametrize("timestamp, expected", TIMESTAMPS)
@pytest.mark.parametrize("module, name, attribute, values", RESPONSES)
def test_should_get_timestamp_with_or_without_fraction(
    module: str,
    name: str,
    attribute: str,
    values: dict,
    timestamp: str,
    expected: datetime,
) -> None:
    response_class = getattr(importlib.import_module(f"gmo_fx.api.{module}"), name)
    items = [{**create_item(timestamp), **values}]

    response = response_class(
        {
            "status": 0,
            "responsetime": timestamp,
            "data": {"list": items} if module in LIST_MODULES else items,
        }
    )

    assert response.response_time == expected
    (item,) = getattr(response, attribute)
    assert item.timestamp == expected.replace(tzinfo=timezone.utc)


@pytest.mark.parametrize("timestamp, expected", TIMESTAMPS)
def test_should_get_ticker_timestamp_with_or_without_fraction(
    timestamp: str, expected: datetime
) -> None:
    data = {
        "symbol": "USD_JPY",
        "ask": "130.6",
        "bid": "130.5",
        "timestamp": timestamp,
        "status": "OPEN",
    }

    response = TickerResponse({"status": 0, "responsetime": timestamp, "data": [data]})

    assert response.tickers[0].timestamp == expected


def test_should_raise_api_error_without_fraction() -> None:
    """小数秒が無くても、ValueErrorではなくGMOのエラーコードが利用側に届く。"""
    with pytest.raises(ApiError) as e:
        Response(
            {
                "status": 5,
                "messages": [
                    {"message_code": "ERR-5003", "message_string": "Too many."}
                ],
                "responsetime": "2026-12-30T05:00:37Z",
            }
        )
    assert e.value.error_code == "ERR-5003"


class TestOrderAccepted(ApiTestBase):
    def test_should_return_order_id_without_fraction(self) -> None:
        """受理された注文のIDを失うと、利用側は注文を追跡できない。"""
        item = {**create_item("2026-12-30T05:00:37Z"), "orderId": 456}
        with patch(
            "gmo_fx.api.api_base.post", return_value=self.create_response(data=[item])
        ):
            response = OrderApi(api_key="", secret_key="")(
                symbol=OrderApi.Symbol.USD_JPY,
                side=OrderApi.Side.BUY,
                size=100,
                execution_type=OrderApi.ExecutionType.MARKET,
            )

        assert [order.order_id for order in response.orders] == [456]
