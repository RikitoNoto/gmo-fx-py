from datetime import datetime


def parse_timestamp(value: str) -> datetime:
    """GMOの応答の時刻（UTC）を、タイムゾーンなしのdatetimeとして読む。

    GMOは`2019-03-19T02:15:06.059Z`のほかに、
    小数秒の無い`2019-03-19T02:15:06Z`も返す。
    """
    time_format = "%Y-%m-%dT%H:%M:%S.%fZ" if "." in value else "%Y-%m-%dT%H:%M:%SZ"
    return datetime.strptime(value, time_format)
