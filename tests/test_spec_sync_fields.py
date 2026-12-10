"""2026-06 ~ 2026-12 샵바이 업데이트로 추가된 응답 필드가 타입대로 파싱되는지."""

from shopby_sdk.base import UnknownEnumValue
from shopby_sdk.clients.admin import PartnerDetailResponse
from shopby_sdk.clients.order import OrderDetailResponse, OrdersResponse, ShippingAddressesResponse
from shopby_sdk.clients.products.models import ExtraProductItem, LikeProductItem, ProductDetailV3Response
from shopby_sdk.shop.product import ProductOptionsResponse


def test_order_detail_coupon_sub_type_and_claim_adjust_amounts():
    detail = OrderDetailResponse.model_validate(
        {
            "orderNo": "202612100000000001",
            "payType": "ROCKET_PAY",
            "couponSubType": "DELIVERY_ALL",
            "payments": [
                {
                    "paymentInfo": {
                        "payType": "EXTERNAL_ORDER",
                        "easyPayInfo": {"payMethod": "CARD", "easyPayPointAmt": "1000"},
                    }
                }
            ],
            "claimInfos": [
                {
                    "claimNo": 10,
                    "returnDeliveryAdjustAmt": 3000,
                    "refundAdjustAmt": -500,
                    "refundAdjustRequestAmt": 1000,
                }
            ],
            "shippings": [
                {"shippingNo": 1, "requestShippingDate": "2026-12-20", "customsIdNumberCertificationNo": "123456"}
            ],
            "orderProducts": [{"orderOptions": [{"orderOptionNo": 1, "freeGiftYn": "Y", "freeGiftDiscountAmt": 0}]}],
        }
    )
    # 신규 enum 값이 선언된 값으로 들어온다 (UnknownEnumValue 아님)
    assert detail.coupon_sub_type == "DELIVERY_ALL"
    assert not isinstance(detail.coupon_sub_type, UnknownEnumValue)
    assert not isinstance(detail.pay_type, UnknownEnumValue)
    assert not isinstance(detail.payments[0].payment_info.pay_type, UnknownEnumValue)

    assert detail.payments[0].payment_info.easy_pay_info.pay_method == "CARD"
    claim = detail.claim_infos[0]
    assert (claim.return_delivery_adjust_amt, claim.refund_adjust_amt, claim.refund_adjust_request_amt) == (
        3000,
        -500,
        1000,
    )
    assert detail.shippings[0].request_shipping_date == "2026-12-20"
    assert detail.shippings[0].customs_id_number_certification_no == "123456"
    assert detail.order_products[0].order_options[0].free_gift_yn == "Y"


def test_orders_v1_1_coupon_nos_and_recurring_delivery():
    resp = OrdersResponse.model_validate(
        {
            "totalCount": 1,
            "contents": [
                {
                    "orderNo": "202612100000000001",
                    "cartCouponNo": 777,
                    "orderSheetInfo": {
                        "cartNos": [1, 2],
                        "payProducts": [
                            {
                                "productNo": 1,
                                "recurringPaymentDelivery": {
                                    "cycleType": "MONTH",
                                    "cycle": 1,
                                    "date": 15,
                                    "dayOfWeek": "MONDAY",
                                },
                            }
                        ],
                    },
                    "deliveryGroups": [
                        {
                            "deliveryNo": 1,
                            "requestShippingDate": None,
                            "orderProducts": [{"productCouponNo": 888}],
                        }
                    ],
                }
            ],
        }
    )
    order = resp.contents[0]
    assert order.cart_coupon_no == 777
    assert order.delivery_groups[0].order_products[0].product_coupon_no == 888
    assert order.order_sheet_info.cart_nos == [1, 2]
    assert order.order_sheet_info.pay_products[0].recurring_payment_delivery.date == 15


def test_product_v3_extra_product_fields():
    fields = ProductDetailV3Response.model_fields
    for name in (
        "extra_product_only",
        "extra_product_title",
        "extra_product_purchase_type",
        "extra_product_min_quantity",
        "extra_product_max_quantity",
        "extra_products",
        "manufacturer",
        "register_ymdt",
        "update_ymdt",
    ):
        assert name in fields, name
        assert not fields[name].is_required(), name

    item = ExtraProductItem.model_validate({"extraProductNo": 20000001, "displayOrder": 1, "required": True})
    assert item.required is True


def test_like_product_coupon_fields():
    item = LikeProductItem.model_construct()
    for name in ("max_coupon_no", "discount_coupon_no", "coupon_discount_rate", "coupon_discount_unit_type"):
        assert name in type(item).model_fields


def test_partner_ecommerce_business_code():
    p = PartnerDetailResponse.model_validate({"partnerNo": 1, "business": {"ecommerceBusinessCode": "K-26-000074"}})
    assert p.business.ecommerce_business_code == "K-26-000074"


def test_shipping_etc_info_accepts_object_and_string():
    """스펙은 string, 실응답은 객체 — 둘 다 받아야 /shipping-addresses 가 깨지지 않는다."""
    base = {"addressNo": 1, "memberNo": 1, "mallNo": 1, "addressType": "BOOK"}
    resp = ShippingAddressesResponse.model_validate(
        {
            "totalCount": 2,
            "contents": [
                {
                    **base,
                    "shippingEtcInfo": {"receiverFirstName": "", "receiverLastName": "", "orderAdditionalInfo": None},
                },
                {**base, "shippingEtcInfo": "여권번호 : M0123456789"},
            ],
        }
    )
    assert resp.contents[0].shipping_etc_info.receiver_first_name == ""
    assert resp.contents[1].shipping_etc_info == "여권번호 : M0123456789"


def test_shop_multi_level_option_leaf_fields():
    """1단 분리형 옵션은 multiLevelOptions[] 노드가 곧 말단 — saleType · 재고가 타입대로 들어온다."""
    resp = ProductOptionsResponse.model_validate(
        {
            "selectType": "MULTI",
            "multiLevelOptions": [
                {
                    "label": "색상",
                    "value": "민트",
                    "optionNo": 11,
                    "saleType": "SOLDOUT",
                    "stockCnt": 0,
                    "forcedSoldOut": True,
                }
            ],
        }
    )
    node = resp.multi_level_options[0]
    assert (node.option_no, node.sale_type, node.stock_cnt, node.forced_sold_out) == (11, "SOLDOUT", 0, True)
