"""Pure decision logic: values in, decisions out.

Nothing here imports Home Assistant, reads a clock or does I/O. Datetimes must carry a
timezone. Python ignores DST changes when it subtracts two datetimes that share a
timezone, so all arithmetic is done in UTC.
"""
