"""让Runtime可以按照异常类型统一捕获和处理"""


# 异常基类
class AgentError(Exception):
    """Base class for expected agent failures."""


class ModelError(AgentError):
    """The model call failed or produced no response."""


class ProtocolError(AgentError):
    """The model response does not follow the decision protocol."""


class ToolError(AgentError):
    """A tool could not be found, validated, or executed."""


class ToolUnavailableError(ToolError):
    """A tool cannot run until its external service configuration is fixed."""


class ToolRegistrationError(AgentError, ValueError):
    """A tool conflicts with an existing registration."""


class StorageError(AgentError):
    """Session state could not be loaded or persisted."""


class ConcurrencyError(StorageError):
    """Session state changed before a stale copy could be saved."""


class LockTimeoutError(AgentError):
    """The current session could not be acquired in time."""


class MaxStepsExceeded(AgentError):
    """The runtime exhausted its step budget."""
