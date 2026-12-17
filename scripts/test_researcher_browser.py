"""Real browser to local FastAPI execution and artifact hash smoke test."""
import hashlib
import json
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    out = Path("results/researcher_browser")
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        try:
            page.goto("http://127.0.0.1:3000", wait_until="networkidle")
            page.get_by_label("Research request").fill("Compare all four planners over 1 deterministic seed.")
            page.get_by_role("button", name="Compile protocol").click()
            expect(page.get_by_role("button", name="Run 4 planner executions")).to_be_enabled(timeout=30000)
            expect(page.locator(".results-block")).to_have_count(0)
            # Invalid JSON shape must not replace the currently valid protocol.
            page.get_by_role("button", name="Edit protocol JSON").click()
            editor = page.get_by_label("Experiment JSON")
            original = editor.input_value()
            editor.fill("{}")
            page.get_by_role("button", name="Apply configuration").click()
            expect(page.locator(".error-message[role=alert]")).to_be_visible(timeout=30000)
            editor.fill(original)
            page.get_by_role("button", name="Apply configuration").click()
            expect(editor).to_have_count(0, timeout=30000)
            expect(page.locator(".error-message[role=alert]")).to_have_count(0)
            # Fail exactly the first experiment-status GET, never a creation/run POST.
            status_route = re.compile(r"http://127\.0\.0\.1:8000/v1/experiments/[^/?]+$")
            failed_status_ids = []
            create_posts = []
            run_posts = []

            def record_request(request):
                if request.method == "POST":
                    if request.url.endswith("/v1/experiments"):
                        create_posts.append(request.url)
                    elif re.search(r"/v1/experiments/[^/?]+/run$", request.url):
                        run_posts.append(request.url)

            def interrupt_status(route):
                if route.request.method == "GET" and not failed_status_ids:
                    failed_status_ids.append(route.request.url.rsplit("/", 1)[-1])
                    route.abort("failed")
                else:
                    route.continue_()

            page.on("request", record_request)
            page.route(status_route, interrupt_status)
            with page.expect_response(lambda r: r.request.method == "POST"
                                      and r.url.endswith("/v1/experiments")) as created:
                page.get_by_role("button", name="Run 4 planner executions").click()
            response = created.value
            assert response.status == 201
            initial = response.json()
            assert initial["summary"] is None
            resume = page.get_by_role("button", name="Resume experiment monitoring")
            expect(resume).to_be_visible(timeout=30000)
            assert failed_status_ids == [initial["experiment_id"]]
            expect(page.locator(".error-message[role=alert]")).to_be_visible()
            resume.click()
            expect(resume).to_have_count(0, timeout=30000)
            expect(page.locator(".results-block")).to_be_visible(timeout=120000)
            expect(page.locator(".results-block .evidence-tag")).to_have_text("Executed evidence")
            expect(page.locator(".results-block tbody tr")).to_have_count(4)
            assert not errors, errors
            base = "http://127.0.0.1:8000"
            result = page.request.get(base + "/v1/experiments/" + initial["experiment_id"] + "/results")
            assert result.ok
            report = result.json()
            assert report["evidence_status"] == "completed"
            assert report["completed_runs"] == report["total_runs"] == 4
            assert report["failed_runs"] == 0
            assert len(create_posts) == len(run_posts) == 1, (create_posts, run_posts)
            assert run_posts[0].endswith("/" + initial["experiment_id"] + "/run")
            page.unroute(status_route, interrupt_status)
            artifact = next(a for a in report["artifacts"] if a["filename"] == "reproducibility_bundle.zip")
            href = page.get_by_role("link", name="reproducibility_bundle.zip", exact=False)
            expect(href).to_have_attribute("href", base + artifact["download_url"])
            download = page.request.get(base + artifact["download_url"])
            assert download.ok
            raw = download.body()
            assert hashlib.sha256(raw).hexdigest() == artifact["sha256"]
            assert len(raw) == artifact["bytes"]
            (out / "reproducibility_bundle.zip").write_bytes(raw)
            (out / "status.json").write_text(json.dumps(report, indent=2))
        finally:
            page.screenshot(path=str(out / "browser.png"), full_page=True)
            (out / "page_errors.json").write_text(json.dumps(errors, indent=2))
            browser.close()


if __name__ == "__main__":
    main()
