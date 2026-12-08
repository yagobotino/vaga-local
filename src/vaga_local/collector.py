"""JobSpy adapter. Never submits applications or uses a language model."""
import math


def text(value):
    if value is None or isinstance(value, float) and math.isnan(value):
        return ""
    return str(value)


def collect(profile):
    from jobspy import scrape_jobs
    # Deliberately start with Indeed only. LinkedIn automation is not enabled.
    frame = scrape_jobs(site_name=["indeed"], search_term=profile["query"],
                        location=profile["location"], country_indeed="brazil",
                        is_remote=profile["remote"], results_wanted=profile["results"],
                        hours_old=168, verbose=0)
    errors = getattr(frame, "attrs", {}).get("errors")
    if errors:
        raise RuntimeError(str(errors))
    jobs = []
    for row in frame.to_dict("records"):
        url = text(row.get("job_url"))
        if url:
            jobs.append({"url": url, "title": text(row.get("title")),
                         "company": text(row.get("company")),
                         "description": text(row.get("description"))})
    return jobs
