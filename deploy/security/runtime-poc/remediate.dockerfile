# Insert only into the isolated collector, before dependency resolution.
COPY poc-sqlite.deb /tmp/poc-sqlite.deb
RUN --network=none echo 'ffc824ffcf0031d997987da0fcca9991bf0e58b650e96f7f1625bef18d1ebfb0  /tmp/poc-sqlite.deb' | sha256sum -c - \
 && test "$(dpkg-deb -f /tmp/poc-sqlite.deb Package)" = libsqlite3-0 \
 && test "$(dpkg-deb -f /tmp/poc-sqlite.deb Architecture)" = amd64 \
 && test "$(dpkg-deb -f /tmp/poc-sqlite.deb Version)" = 3.55.0-1 \
 && dpkg -i /tmp/poc-sqlite.deb \
 && python -c 'import sqlite3; assert sqlite3.sqlite_version == "3.55.0"; print(sqlite3.connect(":memory:").execute("select sqlite_source_id()").fetchone())' \
 && cd /usr/local/lib/python3.14/lib-dynload \
 && rm _uuid.*.so _curses.*.so _curses_panel.*.so readline.*.so
