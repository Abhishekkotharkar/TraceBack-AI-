from pydantic import ValidationError
import pytest
from app.schemas import RecoveryCaseCreate

def test_recovery_case_types_are_limited_and_summary_bounded():
    assert RecoveryCaseCreate(report_type="lost",summary="Phone missing while commuting.").report_type=="lost"
    assert RecoveryCaseCreate(report_type="reset_recovery",summary="Reset phone reinstalled app.").report_type=="reset_recovery"
    with pytest.raises(ValidationError): RecoveryCaseCreate(report_type="telecom_tracking",summary="Please locate via carrier.")
    with pytest.raises(ValidationError): RecoveryCaseCreate(report_type="lost",summary="short")
    with pytest.raises(ValidationError): RecoveryCaseCreate(report_type="stolen",summary="x"*501)
