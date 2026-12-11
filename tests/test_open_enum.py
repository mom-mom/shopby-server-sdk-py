"""응답의 미정의 enum 값은 보존하고, 요청 검증은 엄격하게 유지하는지."""

import httpx
import pytest
from pydantic import ValidationError

from shopby_sdk.base import UnknownEnumValue
from shopby_sdk.clients.admin import ContractStatusUpdateRequest
from shopby_sdk.clients.base import ShopbyServerApiClient
from shopby_sdk.clients.order import OrderDetailResponse
from shopby_sdk.clients.products.models import ProductHistoriesResponse
from shopby_sdk.shop.base import ShopbyShopApiClient
from shopby_sdk.shop.product import ProductOptionsResponse

_server = ShopbyServerApiClient(server_access_token="", server_system_key="")
_shop = ShopbyShopApiClient(client_id="")


def _resp(body) -> httpx.Response:
    return httpx.Response(200, json=body, request=httpx.Request("GET", "https://example.invalid"))


def test_response_keeps_undefined_value_but_request_rejects_typo():
    detail = _server.handle_resp(
        _resp(
            {
                "orderNo": "1",
                "payType": "SOMETHING_NEW_PAY",
                "payments": [{"paymentInfo": {"payType": "CREDIT_CARD"}}],
                "claimInfos": [{"claimNo": 1, "claimStatusType": "CANCEL_SOMETHING_NEW"}],
            }
        ),
        OrderDetailResponse,
    )
    assert isinstance(detail.pay_type, UnknownEnumValue)
    assert type(detail.payments[0].payment_info.pay_type) is str
    assert isinstance(detail.claim_infos[0].claim_status_type, UnknownEnumValue)
    assert detail.model_dump(by_alias=True)["payType"] == "SOMETHING_NEW_PAY"

    # 요청 DTO · 응답 경로 밖의 검증은 미정의 값을 거절한다
    with pytest.raises(ValidationError):
        ContractStatusUpdateRequest.model_validate({"status": "APROVAL", "contractNos": [1]})
    with pytest.raises(ValidationError):
        OrderDetailResponse.model_validate({"payType": "SOMETHING_NEW_PAY"})


def test_option_sale_type_variants_do_not_break_shop_options():
    """v1.2.1 의 SOLD_OUT/SOLDOUT 사고 유형 — 어느 표기가 와도 옵션 전체를 읽는다."""
    resp = _shop.handle_resp(
        _resp(
            {
                "flatOptions": [
                    {"optionNo": 1, "saleType": "SOLDOUT"},
                    {"optionNo": 2, "saleType": "SOLD_OUT"},
                ]
            }
        ),
        ProductOptionsResponse,
    )
    assert [o.sale_type for o in resp.flat_options] == ["SOLDOUT", "SOLD_OUT"]
    assert isinstance(resp.flat_options[1].sale_type, UnknownEnumValue)


def test_bare_list_response():
    items = _server.handle_resp(
        _resp(
            [
                {
                    "modifiedDate": "2026-12-10 10:00:00",
                    "applyStatusType": "BRAND_NEW_STATUS",
                    "saleStatusType": "ONSALE",
                    "saleSettingStatusType": "AVAILABLE_FOR_SALE",
                    "adminName": "a",
                    "confirmAdminName": "b",
                }
            ]
        ),
        ProductHistoriesResponse,
    )
    assert isinstance(items[0].apply_status_type, UnknownEnumValue)
