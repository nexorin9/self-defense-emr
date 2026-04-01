"""Custom exceptions for self-defense-emr project."""


class SelfDefenseError(Exception):
    """Base exception for all project errors."""

    def __init__(self, message: str, details: dict = None):
        """Initialize exception.

        Args:
            message: Error message.
            details: Additional error details.
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self) -> str:
        """String representation."""
        if self.details:
            return f"{self.message} ({self.details})"
        return self.message


class LLMError(SelfDefenseError):
    """Base exception for LLM-related errors."""

    def __init__(
        self,
        message: str,
        provider: str = None,
        model: str = None,
        retryable: bool = True,
        **kwargs
    ):
        """Initialize LLM error.

        Args:
            message: Error message.
            provider: LLM provider name.
            model: Model identifier.
            retryable: Whether this error can be retried.
            **kwargs: Additional details.
        """
        super().__init__(message, kwargs)
        self.provider = provider
        self.model = model
        self.retryable = retryable


class LLMTimeoutError(LLMError):
    """LLM API request timed out."""

    def __init__(self, message: str = "LLM request timed out", **kwargs):
        """Initialize timeout error."""
        super().__init__(message, retryable=True, **kwargs)


class LLMConnectionError(LLMError):
    """Failed to connect to LLM API."""

    def __init__(self, message: str = "Failed to connect to LLM API", **kwargs):
        """Initialize connection error."""
        super().__init__(message, retryable=True, **kwargs)


class LLMAuthenticationError(LLMError):
    """Authentication failed with LLM API."""

    def __init__(self, message: str = "LLM API authentication failed", **kwargs):
        """Initialize authentication error."""
        super().__init__(message, retryable=False, **kwargs)


class LLMQuotaError(LLMError):
    """API quota or rate limit exceeded."""

    def __init__(self, message: str = "LLM API quota exceeded", **kwargs):
        """Initialize quota error."""
        super().__init__(message, retryable=True, **kwargs)


class ParserError(SelfDefenseError):
    """Error parsing medical record data."""

    def __init__(
        self,
        message: str,
        file_path: str = None,
        line_number: int = None,
        **kwargs
    ):
        """Initialize parser error.

        Args:
            message: Error message.
            file_path: File being parsed.
            line_number: Line number where error occurred.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if file_path:
            details["file_path"] = file_path
        if line_number is not None:
            details["line_number"] = line_number
        super().__init__(message, details)
        self.file_path = file_path
        self.line_number = line_number


class RuleMatchError(SelfDefenseError):
    """Error during rule matching process."""

    def __init__(self, message: str, rule_id: str = None, **kwargs):
        """Initialize rule match error.

        Args:
            message: Error message.
            rule_id: ID of rule that caused error.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if rule_id:
            details["rule_id"] = rule_id
        super().__init__(message, details)
        self.rule_id = rule_id


class DialogueError(SelfDefenseError):
    """Error in dialogue processing."""

    def __init__(
        self,
        message: str,
        round_number: int = None,
        dialogue_id: str = None,
        **kwargs
    ):
        """Initialize dialogue error.

        Args:
            message: Error message.
            round_number: Current dialogue round.
            dialogue_id: Dialogue session ID.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if round_number is not None:
            details["round_number"] = round_number
        if dialogue_id:
            details["dialogue_id"] = dialogue_id
        super().__init__(message, details)
        self.round_number = round_number
        self.dialogue_id = dialogue_id


class BatchProcessError(SelfDefenseError):
    """Error during batch processing."""

    def __init__(
        self,
        message: str,
        batch_id: str = None,
        record_index: int = None,
        **kwargs
    ):
        """Initialize batch process error.

        Args:
            message: Error message.
            batch_id: Batch identifier.
            record_index: Index of record that caused error.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if batch_id:
            details["batch_id"] = batch_id
        if record_index is not None:
            details["record_index"] = record_index
        super().__init__(message, details)
        self.batch_id = batch_id
        self.record_index = record_index


class ConfigurationError(SelfDefenseError):
    """Configuration or setup error."""

    def __init__(self, message: str, config_key: str = None, **kwargs):
        """Initialize configuration error.

        Args:
            message: Error message.
            config_key: Configuration key that caused error.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if config_key:
            details["config_key"] = config_key
        super().__init__(message, details)
        self.config_key = config_key


class ValidationError(SelfDefenseError):
    """Data validation error."""

    def __init__(self, message: str, field: str = None, value: any = None, **kwargs):
        """Initialize validation error.

        Args:
            message: Error message.
            field: Field that failed validation.
            value: Invalid value.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if field:
            details["field"] = field
        if value is not None:
            details["value"] = str(value)
        super().__init__(message, details)
        self.field = field
        self.invalid_value = value


class ReportGenerationError(SelfDefenseError):
    """Error generating report."""

    def __init__(
        self,
        message: str,
        report_type: str = None,
        **kwargs
    ):
        """Initialize report generation error.

        Args:
            message: Error message.
            report_type: Type of report being generated.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if report_type:
            details["report_type"] = report_type
        super().__init__(message, details)
        self.report_type = report_type


class CacheError(SelfDefenseError):
    """Error accessing or updating cache."""

    def __init__(self, message: str, cache_key: str = None, **kwargs):
        """Initialize cache error.

        Args:
            message: Error message.
            cache_key: Cache key involved.
            **kwargs: Additional details.
        """
        details = kwargs.copy()
        if cache_key:
            details["cache_key"] = cache_key
        super().__init__(message, details)
        self.cache_key = cache_key