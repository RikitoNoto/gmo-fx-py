from datetime import datetime


def parse_timestamp(value: str) -> datetime:
    """GMOの応答の時刻（UTC）を、タイムゾーンなしのdatetimeとして読む。

    GMOは`2019-03-19T02:15:06.059Z`のほかに、
    小数秒の無い`2019-03-19T02:15:06Z`も返す。
    末尾の`Z`を`fromisoformat`で読めるのはPython 3.11以降。
    """
    return datetime.fromisoformat(value).replace(tzinfo=None)
