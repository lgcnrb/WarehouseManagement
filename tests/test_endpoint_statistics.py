from datetime import datetime, timedelta

import pytest

from wms.db import init_db, make_engine, session_scope
from wms.models import WebAccessLog
from wms.services import web_pages


def test_endpoint_statistics_include_full_period_and_require_settings(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'stats.db'}")
    init_db(engine)
    admin = {"role": "ADMIN"}
    with session_scope(engine) as session:
        def stats(days):
            return web_pages.call(session, admin, "endpoint_stats", "r", {"days": days})

        assert stats(1)["avg"] is None
        with pytest.raises(web_pages.PageError):
            web_pages.call(session, {"role": "OPERATOR"}, "endpoint_stats", "r", {})
        with pytest.raises(web_pages.PageError):
            stats(2)
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        def row(status, ms, path="/api/r/stock", when=today):
            return dict(method="GET", path=path, ts=when, status=status, ms=ms)

        session.execute(WebAccessLog.__table__.insert(), [
            *[row(200, 10)] * 2001, row(404, 20), row(503, 80), row(0, 15),
            row(200, 1000, "/index.html"), row(200, 5, when=today - timedelta(days=1))
        ])
        result = stats(1)
        assert ("POST", "/api/w/setting_save") in result["catalog"]
        assert ("GET", "/api/x/stock") in result["catalog"]
        assert ("POST", "/api/login") in result["catalog"]
        endpoint, = result["endpoints"]
        assert (result["requests"], result["errors"], result["avg"]) == (2004, 3, 10)
        assert (endpoint["client"], endpoint["server"], endpoint["unfinished"], endpoint["peak"]) == (1, 1, 1, 80)
        assert sum(bucket["total"] for bucket in result["timeline"]) == 2004
        weekly = stats(7)
        assert weekly["requests"] == 2005
        assert len(weekly["timeline"]) == 7
    engine.dispose()
