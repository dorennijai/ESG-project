from streamlit.testing.v1 import AppTest
from pathlib import Path


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_app_initial_load():
    app = AppTest.from_file(APP_PATH).run(timeout=10)
    assert not app.exception
    assert app.header
    assert app.header[0].value == "Overview"


def test_required_auth_fails_closed_without_secrets(monkeypatch):
    monkeypatch.setenv("ESG_REQUIRE_AUTH", "true")
    app = AppTest.from_file(APP_PATH).run(timeout=10)
    assert not app.exception
    assert any(
        element.value == "Sign-in configuration is required before this app can be used."
        for element in app.error
    )


def test_workflow_button_is_disabled_without_upload():
    app = AppTest.from_file(APP_PATH).run(timeout=10)
    app.switch_page("app_pages/document_intelligence.py").run(timeout=10)
    assert not app.exception
    assert app.button
    workflow_button = next(
        button for button in app.button
        if button.label == "Run ESG intelligence workflow"
    )
    assert workflow_button.disabled


def test_enterprise_pages_load_without_exceptions():
    app = AppTest.from_file(APP_PATH).run(timeout=10)
    for page_path in (
        "app_pages/overview.py",
        "app_pages/document_intelligence.py",
        "app_pages/agent_workflow.py",
        "app_pages/compliance.py",
        "app_pages/carbon.py",
        "app_pages/evidence.py",
        "app_pages/reports.py",
        "app_pages/settings.py",
    ):
        app.switch_page(page_path).run(timeout=10)
        assert not app.exception


def test_document_upload_enables_workflow_action():
    app = AppTest.from_file(APP_PATH).run(timeout=10)
    app.switch_page("app_pages/document_intelligence.py").run(timeout=10)
    uploader = app.file_uploader(key="esg_document_upload")
    uploader.upload(
        "sample.pdf",
        (Path(APP_PATH).parents[0] / "sample.pdf").read_bytes(),
    )
    app.run(timeout=10)
    assert not app.exception
    workflow_button = next(
        button for button in app.button
        if button.label == "Run ESG intelligence workflow"
    )
    assert not workflow_button.disabled
