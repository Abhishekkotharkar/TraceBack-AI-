import pytest
from pydantic import ValidationError

from app.schemas import (
    OwnershipEvidenceCreate,
    OwnershipEvidenceReview,
    OwnershipTransferCreate,
    OwnershipTransferAccept,
    ManualImeiInput,
    RetailerDeviceCheck,
)


@pytest.mark.parametrize("method", ["sale", "gift", "second_hand"])
def test_supported_transfer_methods_require_e164_buyer(method):
    request = OwnershipTransferCreate(buyer_phone="+919876543210", method=method)
    assert request.buyer_phone == "+919876543210"
    with pytest.raises(ValidationError):
        OwnershipTransferCreate(buyer_phone="9876543210", method=method)


def test_imei_checksum_validation_applies_to_owner_and_retailer_inputs():
    assert ManualImeiInput(imei="490154203237518").imei == "490154203237518"
    assert RetailerDeviceCheck(token="x" * 40, imei="490154203237518").imei == "490154203237518"
    with pytest.raises(ValidationError):
        ManualImeiInput(imei="490154203237519")
    with pytest.raises(ValidationError):
        RetailerDeviceCheck(token="x" * 40, imei="490154203237519")


def test_transfer_invitation_and_document_review_inputs_are_bounded():
    with pytest.raises(ValidationError):
        OwnershipTransferAccept(invitation_token="short")
    claim = OwnershipEvidenceCreate(document_type="purchase_receipt", statement="Invoice was issued by the listed seller.")
    assert claim.document_type == "purchase_receipt"
    with pytest.raises(ValidationError):
        OwnershipEvidenceCreate(document_type="other", statement="short")
    review = OwnershipEvidenceReview(decision="reviewed", original_document_inspected=True, review_reference="CASE-2026-00001", review_note="Original receipt inspected by authorized reviewer.")
    assert review.original_document_inspected
