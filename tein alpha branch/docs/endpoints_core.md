# Core ERP Endpoints Reference

Source: Verified from recorded NIET Cloud portal traffic (`nietcloud.niet.co.in`).

---

## 1. Authentication & Session

### `POST /j_spring_security_check`
- **Method**: POST
- **Content-Type**: `application/x-www-form-urlencoded`
- **Request Body Keys**:
  - `j_username`: Student username/roll number
  - `j_password`: Student password
- **Response**:
  - Status `302 Found` on successful authentication (sets session cookies `JSESSIONID`, `__Host-JUNO_DEVICE`).
  - Redirects to `/home.htm` (exact path check verified).
  - Note: Returned HTTP 500 once during testing when submitted with a wrong password.

### `GET /browser-session-activity.json`
- **Method**: GET
- **Query Params**: None
- **Response Shape**:
  ```json
  {
    "enforced": "bool",
    "activityToken": "str",
    "remainingMs": "int",
    "loginUrl": "str"
  }
  ```

### `POST /browser-session-activity.json`
- **Method**: POST
- **Request Body Keys**:
  - `activityAgeMs`: int
  - `activityToken`: str
  - `human`: bool
  - `workActive`: bool
  - `workAgeMs`: int
  - `workId`: str
- **Response Shape**:
  ```json
  {
    "enforced": "bool",
    "activityToken": "str",
    "remainingMs": "int",
    "loginUrl": "str"
  }
  ```

---

## 2. Student & Academic Information

### `GET /stu_getAcademicInformationNew.json`
- **Method**: GET
- **Query Params**: None
- **Response Shape**:
  ```json
  {
    "AcademicInfo": {
      "courseName": "str",
      "studUniqueNo": "str",
      "studentUniqueId": "str",
      "rollNo": "str",
      "divisionName": "str",
      "academicBatch": "str",
      "semesterName": "str",
      "parentProgramName": "str",
      "enrollmentNo": "str",
      "houseName": "str"
    },
    "hasAcademicInfo": "bool"
  }
  ```

### `GET /stu_getTermsOfStudentForCourceFile.json`
- **Method**: GET
- **Query Params**: None
- **Session Prerequisite**: The terms call returns `[]` unless `/studentCourses.htm` was loaded earlier in the same session. Loading `/studentCourses.htm` initializes the student course/term context in the server-side session.
- **Response Shape**:
  ```json
  [
    {
      "terms": "str",
      "terms2": "str",
      "terms2Name": "str",
      "terms2Status": "bool",
      "teachingStartDate": "str",
      "teachingEndDate": "str",
      "batchsemesterCapacity": "int",
      "semesterId": "int",
      "subjectwiseStudentIds": "str",
      "subejctwiseBatchIds": "str",
      "subjectStudentAndBatchIds": "str"
    }
  ]
  ```

### `GET /stu_checkProfileImage.json`
- **Method**: GET
- **Query Params**: None
- **Session Prerequisite**: `UNKNOWN` whether `/home.htm` must be visited first on a fresh session (HAR `Referer` is `/home.htm`).
- **Response Shape**:
  ```json
  {
    "isImage": "bool"
  }
  ```

### `GET /getStudentProfileImage.json`
- **Method**: GET
- **Query Params**: None (for the logged-in student; profile views may pass optional cache-buster query params)
- **Session Prerequisite**: `UNKNOWN` whether `/home.htm` must be visited first on a fresh session (HAR `Referer` is `/home.htm`).
- **Response Shape**: Raw JPEG binary bytes (`FF D8 FF E0 ... JFIF`, despite the `.json` extension and `application/json` content-type header in the HAR).
- **Note**: Navbar HTML across portal pages also embeds `<img src="/restApi/getStudentProfileImageById.png?ddd=<token>" />` returning the same JPEG image bytes.

---

## 3. Attendance Endpoints

### `GET /stu_getStudentAttendancePercentageSP.json`
- **Method**: GET
- **Query Params**: None
- **Session Prerequisite**: Requires `/home.htm` to have been loaded earlier in the same session (returns an empty body without it; verified live).
- **Response Shape**: `"float"` (e.g. `79.54`) - Single overall percentage displayed on home dashboard.

### `GET /stu_getStudentBatchCourseAttendanceList.json`
- **Method**: GET
- **Query Params**:
  - `batchsemestercapacity`: string (e.g. `"1209"`)
  - `subejctwiseBatchIds`: comma-separated IDs
  - `subjectwisestudentids`: comma-separated IDs
- **Session Prerequisite**: Requires `/studentCourses.htm` to have been loaded in the session.
- **Response Shape**:
  ```json
  [
    {
      "subjectName": "str",
      "subjectId": "int",
      "semesterName": "str",
      "semesterId": "int",
      "subjectwiseBatchId": "int",
      "attendedLecture": "int",
      "absentLecture": "int",
      "subjectCode": "str",
      "subjectwiseStudentId": "int",
      "facultyName": "str",
      "percentageOfLec": "float",
      "medicalLeave": "int",
      "specialLeave": "int",
      "instituteLevelLeave": "int",
      "tatalLeave": "int",
      "stdAttPresentCount": "int",
      "stdAttAbsentCount": "int",
      "stdAttLeaveCount": "int",
      "studentId": "int",
      "totalNoOFSession": "int",
      "encoSubjectId": "str",
      "encoSubBatchId": "str",
      "encoSubjectwiseStudentId": "str",
      "hidePresentODML": "bool",
      "totalUnFreezedAttendance": "int",
      "totalWithOutMakeupLectureCount": "int",
      "studentLockStatus": "bool",
      "showAttCappingProgWise": "bool"
    }
  ]
  ```

### `GET /stu_getSubjectWiseStudentAttendance.json`
- **Method**: GET
- **Query Params**:
  - `encoSubjectwiseStudentId`: str (e.g. `"1211652"`)
- **Response Shape**: Array of individual dated lecture session attendance logs.

---

## 4. Marks & Evaluations

### `GET /stu_getBatchWiseEvaluationMarks.json`
- **Method**: GET
- **Query Params**:
  - `subjectwisebatchId`: str (e.g. `"14262"`)
  - `encoSubStudentId`: str (e.g. `"915121"`)
  - `encoSubjectId`: str (e.g. `"19756"`)
- **Response Shape**:
  ```json
  [
    {
      "Obtainedmarks": "str",
      "emploueeEvalationId": "int",
      "subjectWiswBatchId": "int",
      "parameterName": "str",
      "parameterMarks": "float",
      "parameterStatus": "str",
      "whatYouCanSee": "str",
      "internalMarks": "float"
    }
  ]
  ```

### `GET /stu_getSubjectWiseStudentEvaluationMarks.json`
- **Method**: GET
- **Query Params**:
  - `encosubjectwisebatchId`: str (e.g. `"14262"`)
  - `encoSubStudentId`: str (e.g. `"915121"`)
- **Response Shape**:
  ```json
  [
    {
      "Yourmarks": "float",
      "status": "str",
      "Remarks": "str",
      "parameterName": "str",
      "subParameter": "str",
      "Maxmarks": "float"
    }
  ]
  ```

---

## 5. Timetable & Schedule

### `GET /stu_getTodaysScheduleForStudentLoggedIn.json`
- **Method**: GET
- **Query Params**:
  - `date`: string (Format: `"MMM d,yyyy"` without zero-padding on day and no space after comma, e.g. `"Dec 2,2026"`, `"Nov 16,2026"`, per `studentHome.js` `todaysDate()`)
- **Session Prerequisite**: `UNKNOWN` whether `/home.htm` must be visited first on a fresh session (HAR `Referer` is `/home.htm`).
- **Response Shape**:
  ```json
  [
    {
      "timetable": [
        {
          "instituteCourseBatchSemesterConductedTimeTableId": "str",
          "subjectWisebatchId": "str",
          "subjectId": "str",
          "subShortName": "str",
          "sub": "str",
          "startTimeHM": "str",
          "endTimeHM": "str",
          "recess": "str",
          "infraType": "str",
          "lecDesc": "str",
          "infraName": "str",
          "startTimeHHMMA": "str",
          "endTimeHHMMA": "str",
          "documents": "list",
          "documentUpl": "list"
        }
      ]
    }
  ]
  ```

### `GET /stu_getStudentScheduleList.json`
- **Method**: GET
- **Query Params**:
  - `termId`: str
  - `subjectwisestudentids`: comma-separated IDs
  - `startDate`: string (e.g. `"Nov 01, 2026"`, zero-padded day with space after comma)
  - `endDate`: string (e.g. `"Nov 30, 2026"`)
- **Session Prerequisite**: `UNKNOWN` whether `/studentCourses.htm` must be visited first on a fresh session (HAR `Referer` is `/studentCourses.htm`).
- **Response Shape**:
  ```json
  [
    {
      "instituteCourseBatchSemesterConductedTimetableId": "int",
      "subBatchId": "int",
      "lectureType": "str",
      "lectureDate": "str",
      "dayName": "str",
      "classRoom": "str",
      "lecStartTime": "str",
      "lecEndTime": "str",
      "sessionNo": "str",
      "empId": "str",
      "employeeId": "str",
      "employeeId1": "str",
      "employeeId2": "str",
      "employeeI3": "str",
      "prerequisitesForlecture": "str",
      "externalWebEventsId": "str",
      "sharedLink": "str",
      "guestLecDescription": "str",
      "subjectName": "str",
      "subjectCode": "str",
      "employeeName": "str",
      "sharedStatus": "str"
    }
  ]
  ```

---

## 6. Fees & Payments

### `GET /stu_getfeestructureDetailsbyStudentIdofstudentSide.json`
- **Method**: GET
- **Query Params**: None
- **Response Shape**:
  ```json
  [
    [
      {
        "studentname": "str",
        "StudentId": "int",
        "rollNo": "str",
        "grNo": "str",
        "batch": "str",
        "instituteId": "int"
      }
    ]
  ]
  ```

### `GET /stu_getFeePaymentDetailsForApplicant.json`
- **Method**: GET
- **Query Params**: None
- **Response Shape**: Nested arrays containing payment heads (`feeHeads`: e.g. `"Tuition Fees=103100, External Exam Fees=7500, ..."`) and transaction details.

---

## 7. Assignments & Course Materials

### `GET /stu_getStudentAssignments.json`
- **Method**: GET
- **Query Params**: None
- **Response Shape**:
  ```json
  {
    "CountAssignment": "str"
  }
  ```

### `POST /stu_getStudentCourseMaterialDetail.json`
- **Method**: POST
- **Request Body Keys**:
  - `subjectwiseStudentIdsString`: comma-separated IDs
  - `subjectwiseBatchIdsString`: comma-separated IDs
- **Response Shape**: List of course materials, lecture notes, syllabus PDFs.

---

## 8. Academic Calendar & Holidays

### `POST /stu_loadEventsForStudentAcademic.json`
- **Method**: POST
- **Query Params**:
  - `nextPrevToday`: string (e.g. `"0"`)
  - `teachingPlanStartDate`: string (e.g. `"Jun 20,2026"`)
  - `teachingPlanEndDate`: string (e.g. `"Jan 31,2027"`)
- **Response Shape**:
  ```json
  {
    "requestMonth": {
      "selectedMonth": "int",
      "selectedYear": "int"
    },
    "events": [
      {
        "startDate": "str",
        "endDate": "str",
        "eventName": "str",
        "eventId": "int",
        "color": "str"
      }
    ]
  }
  ```

### `GET /stu_studentHolidayList.json`
- **Method**: GET
- **Query Params**: None
- **Response Shape**:
  ```json
  [
    {
      "holidayDate": "str",
      "holidayId": "str",
      "holidayReason": "str",
      "courseName": "str"
    }
  ]
  ```

---

## 9. Leaves & Student Requests

### `GET /stu_leaveHistory.json`
- **Method**: GET
- **Query Params**: None
- **Response Shape**: Array of applied student leaves, statuses, and approved dates.
