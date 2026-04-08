# Lecturer Data Issues Fixed

## Date: March 21, 2026

## Issues Found & Fixed

### 1. ✅ Course Sections - No Students Enrolled
**Problem**: Lecturer had 26 sections in current term but all showed 0 students

**Root Cause**: Students were imported with grades, but no Enrollment records were created

**Solution**: Created `enroll_students_by_class.py` script
- Enrolled all K17 students (637 students) into current term sections
- Created 10,542 enrollment records
- Updated `current_students` count for all sections

**Result**:
- KETCĐR-01: 229 students
- DNU1004-01: 637 students  
- FIT4201-01: 49 students
- And 23 more sections with students

### 2. ✅ WebSocket Connection Error in GroupChat
**Problem**: 
```
Failed to construct 'WebSocket': The URL 'ws://localhost:11134http://localhost:11620/social/chat/ws/1?token=...' is invalid
```

**Root Cause**: WebSocket URL was constructed incorrectly
- `API_BASE_URL` already contains full URL (http://localhost:11620/api)
- Code was adding `window.location.host` again, causing duplication

**Solution**: Fixed in `frontend/src/pages/GroupChat.tsx`
```typescript
// Before (WRONG):
const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const wsUrl = `${wsProtocol}//${window.location.host}${API_BASE_URL}/social/chat/ws/${selectedGroup.id}?token=${token}`;

// After (CORRECT):
const apiUrl = API_BASE_URL.replace(/^http/, 'ws');
const wsUrl = `${apiUrl}/social/chat/ws/${selectedGroup.id}?token=${token}`;
```

### 3. ⏳ Social Chat - Auto-join 0 Groups
**Problem**: `Joined 0 groups` message

**Status**: Needs investigation
- Lecturer should auto-join groups based on their sections
- May need to check auto-join logic in backend

### 4. ⏳ AI Agent Panel - All F Grades for KETCĐR
**Problem**: Grade distribution shows 100% F for KETCĐR course

**Status**: Needs investigation
- Check if KETCĐR grades were imported correctly
- May be a data issue or calculation issue

### 5. ⏳ Schedule (Thời khóa biểu) - Empty
**Status**: Needs investigation
- Sections have no schedule data (day_of_week, start_period, end_period)
- Need to populate schedule data

### 6. ⏳ Class List (Danh sách lớp) - Empty
**Status**: Needs investigation
- May be filtering issue
- Need to check API endpoint

## Files Created/Modified

### Backend Scripts
1. `backend/check_lecturer_data.py` - Diagnostic script
2. `backend/enroll_students_by_class.py` - Enrollment script
3. `backend/LECTURER_DATA_FIX.md` - This document

### Frontend Fixes
1. `frontend/src/pages/GroupChat.tsx` - Fixed WebSocket URL

## Next Steps

1. **Social Chat Auto-join**
   - Check `/social/chat/auto-join` endpoint
   - Verify group creation logic for lecturers

2. **KETCĐR Grades**
   - Query grades for KETCĐR course
   - Check if data was imported correctly
   - Verify grade calculation logic

3. **Schedule Data**
   - Populate `day_of_week`, `start_period`, `end_period` for sections
   - May need to parse from original data or generate

4. **Class List**
   - Check API endpoint filtering
   - Verify lecturer-class relationship

## Database State

### Current Term
- Name: "Học kỳ 0 - K17"
- Sections: 26
- Students enrolled: 10,542 enrollments

### Lecturer (gv.default@test.dnu.edu.vn)
- User ID: 43
- Lecturer ID: 8
- Total sections: 276 (all terms)
- Current term sections: 26 (now with students!)

### Students
- Total K17 students: 637
- Classes: 14 (D17CNTT1-13, D17KHMT1)
- All enrolled in current term sections
