# Zalo Tools Fix - Context Passing Issue

## Problem
The Zalo lecturer tools were not automatically extracting `lecturer_id` from context. When users asked "Cho tôi list nhóm zalo", the AI would respond asking for lecturer_id instead of automatically getting it from the logged-in user's context.

## Root Cause Analysis

### Issue 1: Context Not Passed to Tools
The ReAct agent's `_execute_tool` method was calling `tool.execute(**tool_input)` but NOT passing the `context` dictionary that contains `user_info` with `lecturer_id`.

### Issue 2: Parameter Validator Filtering Context
The `parameter_validator.validate_tool_parameters()` was only keeping parameters defined in `param_definitions`, which meant the `context` parameter was being filtered out even when passed.

### Issue 3: Missing Zalo Keywords in Streaming
The `process_stream` method only triggered ReAct tools for specific keywords in `_DATA_KEYWORDS`, but Zalo-related keywords were missing.

## Solution

### 1. Modified ReAct Agent to Pass Context (backend/app/services/react_agent.py)

**Changes:**
- Added `self._context = context` in both `run_stream()` and `run()` methods to store context
- Modified `_execute_tool()` to pass context to tool execution:
  ```python
  if hasattr(self, '_context'):
      tool_input['context'] = self._context
  result = await tool.execute(**tool_input)
  ```

### 2. Fixed Parameter Validator (backend/app/services/parameter_validator.py)

**Critical Fix:**
Added logic to preserve `context` parameter during validation:
```python
# Preserve context if provided (for auto-extraction of user info)
if 'context' in params:
    validated['context'] = params['context']
```

This ensures that `context` is not filtered out by the validator and reaches the tool functions.

### 3. Added Zalo Keywords (backend/app/services/multi_agent_system.py)

Added Zalo-related keywords to `_DATA_KEYWORDS` in `process_stream`:
```python
# Zalo keywords for lecturers
'zalo', 'nhóm', 'group', 'gửi tin', 'thông báo', 'nhắc nhở',
'danh sách', 'list', 'xem', 'cho tôi', 'sinh viên',
```

### 4. Fixed Zalo Tool Field Names (backend/app/services/zalo_lecturer_tools.py)

**Database Model Fields:**
- `ZaloGroup.zalo_group_id` (not `group_id`)
- `ZaloGroup.is_active` (filter for active groups)
- `ZaloGroupMember` (not `ZaloMember`)
- `ZaloMessage.is_from_student` (not `is_from_bot`)
- `ZaloMessage.created_at` (not `timestamp`)

**Updated Functions:**
- `list_zalo_groups()` - Fixed field names, added `is_active` filter, count members from relationship
- `send_zalo_group_message()` - Fixed field names, use `is_from_student=False`
- `get_zalo_group_info()` - Fixed field names, use `ZaloGroupMember` model
- `schedule_zalo_reminder()` - Use `ZaloReminder` model instead of `ZaloEvent`

**Updated Tool Parameters:**
- Changed `group_id` → `zalo_group_id` in all tool definitions
- Enhanced tool descriptions to make it clear that `lecturer_id` is auto-extracted

### 5. Added Sample Data (backend/add_sample_zalo_groups.py)

Created script to add 3 sample Zalo groups for testing:
- CNTT K19 - Lập trình Web (group_cntt_k19)
- KHMT K18 - Cấu trúc dữ liệu (group_khmt_k18)
- HTTT K19 - Cơ sở dữ liệu (group_httt_k19)

### 6. Added Test Script (backend/test_zalo_context.py)

Created comprehensive test to verify context passing works correctly.

## How It Works Now

1. User logs in as lecturer → `lecturer_id` is stored in session
2. User asks "Cho tôi danh sách nhóm Zalo"
3. Backend builds context with `user_info: { lecturer_id: X }`
4. ReAct agent stores context in `self._context`
5. When tool is called, agent adds `context` to `tool_input`
6. Parameter validator preserves `context` in validated params
7. Tool receives `context` in `**kwargs`
8. Tool extracts `lecturer_id` from `kwargs.get('context', {}).get('user_info', {}).get('lecturer_id')`
9. Tool queries database with `lecturer_id` automatically

## Testing

Run the sample data script:
```bash
cd backend
python add_sample_zalo_groups.py
```

Run the test script:
```bash
cd backend
python test_zalo_context.py
```

Expected output:
```
✅ Testing with lecturer: ID=1, Code=GV001
🔑 lecturer_id in context: 1
💬 Query: Cho tôi danh sách nhóm Zalo
✅ Tool was called: list_zalo_groups
✅ Got 1 observations
✅ Final Answer: [Shows 3 Zalo groups in table format]
```

Test queries in the UI:
- "Cho tôi danh sách nhóm Zalo"
- "Nhóm Zalo nào có nhiều sinh viên nhất?"
- "Gửi tin nhắn nhắc nhở nộp bài tập đến nhóm CNTT K19"

## Files Modified

1. `backend/app/services/react_agent.py` - Store and pass context to tools
2. `backend/app/services/parameter_validator.py` - Preserve context during validation ⭐ KEY FIX
3. `backend/app/services/multi_agent_system.py` - Add Zalo keywords to trigger ReAct
4. `backend/app/services/agent_tools.py` - Add logging for **kwargs detection
5. `backend/app/services/zalo_lecturer_tools.py` - Fix field names, enhance descriptions
6. `backend/add_sample_zalo_groups.py` - Sample data script (new)
7. `backend/test_zalo_context.py` - Test script (new)

## Status

✅ Context is properly passed to tools
✅ Parameter validator preserves context
✅ Zalo tools automatically extract lecturer_id
✅ Database field names corrected
✅ Sample data added for testing
✅ Tools are registered in agent_tools.py
✅ Test script confirms everything works

The AI now understands Zalo-related queries and automatically uses the logged-in lecturer's ID without asking!
