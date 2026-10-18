class StreamStatsError(Exception):
    pass

class StreamTimeError(StreamStatsError):
    pass

class StreamEventError(StreamStatsError):
    pass

class StreamFormatError(StreamStatsError):
    pass

class FileNameError(StreamStatsError):
    pass

class FileFormatError(StreamStatsError):
    pass
