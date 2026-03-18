import json
from typing import Any

from core.tools.entities.tool_entities import ToolParameter


class ToolParameterConverter:
    @staticmethod
    def get_parameter_type(parameter_type: str | ToolParameter.ToolParameterType) -> str:
        # Normalize to string for comparison (ToolParameterType is str enum)
        typ = parameter_type.value if isinstance(parameter_type, ToolParameter.ToolParameterType) else str(parameter_type)
        match typ:
            case 'string' | 'secret-input' | 'select':
                return 'string'
            case 'boolean':
                return 'boolean'
            case 'number':
                return 'number'
            case 'array':
                return 'array'
            case 'object':
                return 'object'
            case _:
                raise ValueError(f"Unsupported parameter type {parameter_type}")

    @staticmethod
    def cast_parameter_by_type(value: Any, parameter_type: str | ToolParameter.ToolParameterType) -> Any:
        """
        Convert tool parameter value to correct type.
        Based on Dify's cast_parameter_value in core/plugin/entities/parameters.py
        """
        # Normalize to string for comparison
        typ = parameter_type.value if isinstance(parameter_type, ToolParameter.ToolParameterType) else str(parameter_type)

        try:
            match typ:
                case 'string' | 'secret-input' | 'select' | 'checkbox' | 'dynamic_select':
                    if value is None:
                        return ''
                    return value if isinstance(value, str) else str(value)

                case 'boolean':
                    if value is None:
                        return False
                    elif isinstance(value, str):
                        match value.lower():
                            case 'true' | 'yes' | 'y' | '1':
                                return True
                            case 'false' | 'no' | 'n' | '0':
                                return False
                            case _:
                                return bool(value)
                    else:
                        return value if isinstance(value, bool) else bool(value)

                case 'number':
                    if isinstance(value, (int, float)):
                        return value
                    elif isinstance(value, str) and value:
                        if '.' in value:
                            return float(value)
                        else:
                            return int(value)

                case 'system_files' | 'files':
                    if not isinstance(value, list):
                        return [value]
                    return value

                case 'file':
                    if isinstance(value, list):
                        if len(value) != 1:
                            raise ValueError("This parameter only accepts one file but got multiple files.")
                        return value[0]
                    return value

                case 'any':
                    if value and not isinstance(value, (str, dict, list, int, float)):
                        raise ValueError("The value must be a string, dictionary, list or number.")
                    return value

                case 'array':
                    if isinstance(value, list):
                        return value
                    # Try to parse JSON string for arrays
                    if isinstance(value, str):
                        try:
                            parsed_value = json.loads(value)
                            if isinstance(parsed_value, list):
                                return parsed_value
                        except (json.JSONDecodeError, ValueError):
                            pass
                    return [value] if value is not None else []

                case 'object':
                    if isinstance(value, dict):
                        return value
                    # Try to parse JSON string for objects
                    if isinstance(value, str):
                        try:
                            parsed_value = json.loads(value)
                            if isinstance(parsed_value, dict):
                                return parsed_value
                        except (json.JSONDecodeError, ValueError):
                            pass
                    return {}

                case _:
                    return str(value)

        except ValueError:
            raise
        except Exception:
            raise ValueError(f"The tool parameter value {value} is not in correct type of {parameter_type}.")
