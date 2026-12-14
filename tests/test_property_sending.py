from property_sending import build_workflow


def test_property_domain_uses_txt_records_for_spf_and_dmarc() -> None:
    workflow = build_workflow("mail.riverbend.example")

    assert workflow.spf.startswith("v=spf1 ")
    assert workflow.dmarc.startswith("v=DMARC1;")
    assert workflow.dkim_name == "infrai._domainkey"
    assert workflow.domain == "mail.riverbend.example"
