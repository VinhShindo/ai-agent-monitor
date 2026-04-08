"""
Parameter Validator - Strict validation for tool parameters
Prevents LLM hallucinations and invalid inputs from causing crashes
"""
import logging
from typing import Any, Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Raised when parameter validation fails"""
    pass


class ParameterValidator:
    """Validator for tool parameters with strict type and constraint checking"""
    
    @staticmethod
    def validate_type(value: Any, expected_type: str, param_name: str) -> Any:
        """
        Validate parameter type and attempt conversion
        
        Args:
            value: Parameter value to validate
            expected_type: Expected type as string ('string', 'number', 'boolean', 'object', 'array')
            param_name: Parameter name for error messages
            
        Returns:
            Validated/converted value
            
        Raises:
            ValidationError: If validation fails
        """
        if expected_type == 'string':
            if not isinstance(value, str):
                try:
                    return str(value)
                except:
                    raise ValidationError(f"Parameter '{param_name}' must be string, got {type(value).__name__}")
            return value
        
        elif expected_type == 'number':
            if not isinstance(value, (int, float)):
                try:
                    # Try int first, then float
                    if '.' in str(value):
                        return float(value)
                    return int(value)
                except:
                    raise ValidationError(f"Parameter '{param_name}' must be number, got {type(value).__name__}")
            return value
        
        elif expected_type == 'boolean':
            if not isinstance(value, bool):
                # Try to convert common boolean representations
                if str(value).lower() in ('true', '1', 'yes'):
                    return True
                elif str(value).lower() in ('false', '0', 'no'):
                    return False
                else:
                    raise ValidationError(f"Parameter '{param_name}' must be boolean, got {value}")
            return value
        
        elif expected_type == 'object':
            if not isinstance(value, dict):
                raise ValidationError(f"Parameter '{param_name}' must be object/dict, got {type(value).__name__}")
            return value
        
        elif expected_type == 'array':
            if not isinstance(value, list):
                # Try to convert if it's a single value
                if isinstance(value, (str, int, float, dict)):
                    logger.warning(f"Converting single value to array for '{param_name}'")
                    return [value]
                raise ValidationError(f"Parameter '{param_name}' must be array/list, got {type(value).__name__}")
            return value
        
        else:
            logger.warning(f"Unknown type '{expected_type}' for parameter '{param_name}', skipping type validation")
            return value
    
    @staticmethod
    def validate_enum(value: Any, enum_values: List[str], param_name: str) -> Any:
        """
        Validate that value is in allowed enum values
        
        Args:
            value: Parameter value to validate
            enum_values: List of allowed values
            param_name: Parameter name for error messages
            
        Returns:
            Validated value
            
        Raises:
            ValidationError: If value not in enum
        """
        if value not in enum_values:
            raise ValidationError(
                f"Parameter '{param_name}' must be one of {enum_values}, got '{value}'"
            )
        return value
    
    @staticmethod
    def validate_required(params: Dict[str, Any], required_params: List[str]) -> None:
        """
        Validate that all required parameters are present
        
        Args:
            params: Dictionary of provided parameters
            required_params: List of required parameter names
            
        Raises:
            ValidationError: If required parameter is missing
        """
        missing = [p for p in required_params if p not in params or params[p] is None]
        if missing:
            raise ValidationError(f"Missing required parameters: {', '.join(missing)}")
    
    @staticmethod
    def validate_range(value: Any, min_val: Optional[float] = None, 
                      max_val: Optional[float] = None, param_name: str = "") -> Any:
        """
        Validate numeric value is within range
        
        Args:
            value: Numeric value to validate
            min_val: Minimum allowed value (inclusive)
            max_val: Maximum allowed value (inclusive)
            param_name: Parameter name for error messages
            
        Returns:
            Validated value
            
        Raises:
            ValidationError: If value out of range
        """
        try:
            num_val = float(value)
        except:
            raise ValidationError(f"Parameter '{param_name}' must be numeric for range validation")
        
        if min_val is not None and num_val < min_val:
            raise ValidationError(f"Parameter '{param_name}' must be >= {min_val}, got {num_val}")
        
        if max_val is not None and num_val > max_val:
            raise ValidationError(f"Parameter '{param_name}' must be <= {max_val}, got {num_val}")
        
        return value
    
    @staticmethod
    def validate_string_length(value: str, min_len: Optional[int] = None,
                               max_len: Optional[int] = None, param_name: str = "") -> str:
        """
        Validate string length
        
        Args:
            value: String value to validate
            min_len: Minimum length
            max_len: Maximum length
            param_name: Parameter name for error messages
            
        Returns:
            Validated value
            
        Raises:
            ValidationError: If length invalid
        """
        length = len(value)
        
        if min_len is not None and length < min_len:
            raise ValidationError(f"Parameter '{param_name}' must be at least {min_len} characters, got {length}")
        
        if max_len is not None and length > max_len:
            raise ValidationError(f"Parameter '{param_name}' must be at most {max_len} characters, got {length}")
        
        return value
    
    @staticmethod
    def validate_tool_parameters(tool_name: str, params: Dict[str, Any], 
                                 param_definitions: List) -> Dict[str, Any]:
        """
        Comprehensive validation of tool parameters
        
        Args:
            tool_name: Name of the tool for error messages
            params: Parameters provided by LLM
            param_definitions: List of ToolParameter objects
            
        Returns:
            Validated and converted parameters
            
        Raises:
            ValidationError: If validation fails
        """
        validated = {}
        
        # Preserve context if provided (for auto-extraction of user info)
        if 'context' in params:
            validated['context'] = params['context']
        
        # Check required parameters
        required = [p.name for p in param_definitions if p.required]
        ParameterValidator.validate_required(params, required)
        
        # Validate each parameter
        for param_def in param_definitions:
            param_name = param_def.name
            
            # Skip if optional and not provided
            if not param_def.required and param_name not in params:
                continue
            
            # Get value (use default if not provided)
            if param_name not in params:
                if param_def.default is not None:
                    validated[param_name] = param_def.default
                continue
            
            value = params[param_name]
            
            try:
                # Type validation and conversion
                value = ParameterValidator.validate_type(value, param_def.type, param_name)
                
                # Enum validation
                if param_def.enum:
                    value = ParameterValidator.validate_enum(value, param_def.enum, param_name)
                
                # Store validated value
                validated[param_name] = value
                
            except ValidationError as e:
                logger.error(f"Tool '{tool_name}' parameter validation failed: {e}")
                raise ValidationError(f"Tool '{tool_name}': {str(e)}")
        
        return validated


# Global validator instance
parameter_validator = ParameterValidator()
