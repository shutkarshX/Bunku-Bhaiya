# GLOSSARY & DOMAIN DICTIONARY

This file is the single source of truth for all domain concepts and naming across TEIN.
Before using or proposing any variable or field name in code, consult this glossary.
**Never invent synonyms.** (e.g. Do not use `present`, `total_classes`, or `classes_attended`).

---

## 1. Authentication & Identity
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `username` | Student roll number or portal user ID | `j_username` |
| `password` | Student portal password | `j_password` |
| `session_token` | Active session or activity token | `activityToken` |

---

## 2. Terms & Semesters
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `semester_id` | Numeric semester/term identifier | `semesterId` |
| `name` | Human-readable term name (e.g., `"SEM-III"`) | `terms2Name` |
| `is_active` | Whether term is marked active (`UNKNOWN` if 0 or >1 can be true between semesters) | `terms2Status` |
| `teaching_start_date` | Semester teaching start date string | `teachingStartDate` |
| `teaching_end_date` | Semester teaching end date string | `teachingEndDate` |
| `capacity` | Batch semester capacity string passed to attendance endpoint | `batchsemesterCapacity` |
| `batch_ids` | Comma-separated subject batch IDs for the term | `subejctwiseBatchIds` |
| `student_ids` | Comma-separated subjectwise student IDs for the term | `subjectwiseStudentIds` |
| `student_batch_pairs` | Comma-separated `studentId_batchId` pairs (`UNKNOWN` where used) | `subjectStudentAndBatchIds` |

---

## 3. Attendance & Metrics (All 28 Keys from Subject List)

### Core & Required Metrics
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `subject_id` | Internal numeric ID of the subject | `subjectId` |
| `subject_code` | Course/subject code (e.g., `"CCSDS0302"`) | `subjectCode` |
| `subject_name` | Full name of the subject | `subjectName` |
| `attended` | Confirmed lectures the student was present for | `attendedLecture` |
| `absent` | Confirmed non-present lectures (`student_absent_count + approved_leaves`, includes approved leaves) | `absentLecture` |
| `held` | Total confirmed lectures conducted (`attended + absent`) | `totalWithOutMakeupLectureCount` |
| `percentage` | Current attendance percentage (`attended / held * 100`) | `percentageOfLec` |
| `threshold` | Target attendance minimum (default: `75.0`) | N/A (Client/Config) |

### Freeze & Leaves (Required)
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `unfreezed` | Conducted classes whose attendance is not entered/frozen yet | `totalUnFreezedAttendance` |
| `approved_leaves` | Approved leave count (`stdAttLeaveCount`); verified included inside `absentLecture` and excluded from `attendedLecture` | `stdAttLeaveCount` |
| `medical_leave` | Medical leave count (`UNKNOWN` non-zero relationship to `approved_leaves`) | `medicalLeave` |
| `special_leave` | Special leave count (`UNKNOWN` non-zero relationship to `approved_leaves`) | `specialLeave` |
| `institute_leave` | Institute-level leave count (`UNKNOWN` non-zero relationship to `approved_leaves`) | `instituteLevelLeave` |
| `total_leave` | Portal leave total; verified equal to `stdAttLeaveCount` in non-zero NIET data (`UNKNOWN` when `medicalLeave`/others are non-zero; ERP typo) | `tatalLeave` |

### Metadata, Flags & Identifiers (Optional with Defaults)
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `faculty_name` | Name of the assigned instructor(s) | `facultyName` |
| `planned_sessions` | Scheduled course session cap/placeholder (e.g. `42`, `100`, `150`, `500`) | `totalNoOFSession` |
| `student_present_count` | Pure present count (matches `attendedLecture` in captured non-zero leave data) | `stdAttPresentCount` |
| `student_absent_count` | Pure unexcused absent count (`absentLecture - stdAttLeaveCount`); displayed in NIET's "Absent Count" column | `stdAttAbsentCount` |
| `semester_name` | Human-readable semester label (e.g., `"SEM-III"`) | `semesterName` |
| `student_id` | Internal numeric student ID | `studentId` |
| `subjectwise_batch_id` | Numeric subject-batch enrollment ID | `subjectwiseBatchId` |
| `subjectwise_student_id` | Numeric student-subject enrollment ID | `subjectwiseStudentId` |
| `enco_subject_id` | Encoded/string subject-student ID (`UNKNOWN` exact server rule) | `encoSubjectId` |
| `enco_sub_batch_id` | Encoded/string sub-batch ID (`UNKNOWN` exact server rule) | `encoSubBatchId` |
| `enco_subjectwise_student_id` | Query parameter ID for lecture-by-lecture attendance drilldown | `encoSubjectwiseStudentId` |
| `is_locked` | Student attendance lock flag (`UNKNOWN` trigger condition) | `studentLockStatus` |
| `hide_present_odml` | Portal flag hiding OD/ML total (`UNKNOWN` trigger condition) | `hidePresentODML` |
| `show_att_capping` | Portal flag enabling OD/ML capping endpoint (`UNKNOWN` trigger condition) | `showAttCappingProgWise` |

---

### Subject Lecture Logs (`stu_getSubjectWiseStudentAttendance.json`)
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `lecture_date` | Lecture date string (e.g., `"Jul 14, 2026"`) | `Date` |
| `start_time` | Lecture start time (e.g., `"09:10 AM"`) | `stime` |
| `end_time` | Lecture end time (e.g., `"10:00 AM"`) | `etime` |
| `session_no` | Lecture session number string (e.g., `"1"`, `"2"`) | `sessionNo` |
| `mark` | Attendance mark (`"P"` present, `"A"` absent, `"E"` verified approved leave/excused; `"L"` leave in portal UI; unfreezed/other values `UNKNOWN`) | `presenty` |
| `consecutive_lectures` | Number of consecutive lecture slots | `noOfConsicativeLectur` |
| `makeup_label` | Makeup class indicator (`""` when normal; non-empty values `UNKNOWN`) | `isMackupClass` |

---

## 4. Math & Calculation Results
| Official Code Name | Definition | Formula / Logic |
| :--- | :--- | :--- |
| `effective_percentage` | OD/ML leave-adjusted percentage (`UNKNOWN` capping rules when `show_att_capping=True`) | `(attended + approved_leaves) / held * 100` |
| `can_bunk` | Max lectures that can be missed while staying $\ge threshold$ | $\lfloor \frac{\text{attended} - (\text{threshold} \times \text{held})}{threshold} \rfloor$ (if $\% \ge threshold$, else `0`) |
| `must_attend` | Consecutive lectures student must attend to reach $threshold$ | $\lceil \frac{(\text{threshold} \times \text{held}) - \text{attended}}{1 - threshold} \rceil$ (if $\% < threshold$, else `0`) |
| `status` | Categorical health status | `"safe"` ($\ge 75\%$), `"warning"` ($65-74\%$), `"critical"` ($< 65\%$) |

---

## 5. Schedule & Timetable

### Homepage Today's Schedule (`stu_getTodaysScheduleForStudentLoggedIn.json` — 15 Keys)
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `timetable_id` | Conducted timetable slot ID | `instituteCourseBatchSemesterConductedTimeTableId` |
| `subjectwise_batch_id` | Subjectwise batch ID string | `subjectWisebatchId` |
| `subject_id` | Subject ID string | `subjectId` |
| `subject_short_name` | Short subject code/name | `subShortName` |
| `subject_code` | Subject code | `sub` |
| `start_time` | Slot start time in 12h format (e.g., `"09:10 AM"`) | `startTimeHHMMA` |
| `end_time` | Slot end time in 12h format (e.g., `"10:00 AM"`) | `endTimeHHMMA` |
| `start_time_24h` | Slot start time in 24h format (e.g., `"09:10:00"`) | `startTimeHM` |
| `end_time_24h` | Slot end time in 24h format (e.g., `"10:00:00"`) | `endTimeHM` |
| `lecture_description` | Lecture label / faculty initials (e.g., `"DS"`, `"AKC"`) | `lecDesc` |
| `recess` | Recess/break flag (`""` in HAR; non-empty values `UNKNOWN`) | `recess` |
| `room` | Infrastructure / room name (`""` in HAR; `UNKNOWN`) | `infraName` |
| `infra_type` | Infrastructure type (`""` in HAR; `UNKNOWN`) | `infraType` |
| `documents` | Attached lecture documents (`[]` in HAR; `UNKNOWN`) | `documents` |
| `documents_uploaded` | Uploaded documents (`[]` in HAR; `UNKNOWN`) | `documentUpl` |

### Course Schedule List (`stu_getStudentScheduleList.json` — 22 Keys)
| Official Code Name | Definition | Portal/ERP Equivalent |
| :--- | :--- | :--- |
| `timetable_id` | Conducted timetable slot ID (`int`) | `instituteCourseBatchSemesterConductedTimetableId` |
| `sub_batch_id` | Subject batch ID (`int`) | `subBatchId` |
| `lecture_type` | Session type (e.g., `"LECTURE"`) | `lectureType` |
| `lecture_date` | Lecture date string (e.g., `"Nov 03, 2026"`) | `lectureDate` |
| `day_name` | Day of the week (e.g., `"Tuesday"`) | `dayName` |
| `room` | Classroom or lab identifier (`""` in HAR) | `classRoom` |
| `start_time` | Lecture start time (e.g., `"09:10 AM"`) | `lecStartTime` |
| `end_time` | Lecture end time (e.g., `"10:00 AM"`) | `lecEndTime` |
| `session_no` | Lecture session number string (e.g., `"71"`) | `sessionNo` |
| `subject_name` | Full name of the subject | `subjectName` |
| `subject_code` | Course/subject code | `subjectCode` |
| `faculty_name` | Assigned instructor full name | `employeeName` |
| `emp_id` | Faculty employee code (e.g., `"2K22F095"`) | `empId` |
| `employee_id` | Mirror faculty employee code (`UNKNOWN` if ever differs from `empId`) | `employeeId` |
| `employee_id_1` | Extra instructor slot 1 (`""` in HAR; `UNKNOWN`) | `employeeId1` |
| `employee_id_2` | Extra instructor slot 2 (`""` in HAR; `UNKNOWN`) | `employeeId2` |
| `employee_id_3` | Extra instructor slot 3 (`""` in HAR; `UNKNOWN` — ERP typo `employeeI3`) | `employeeI3` |
| `prerequisites` | Lecture prerequisites (`""` in HAR; `UNKNOWN`) | `prerequisitesForlecture` |
| `external_web_events_id` | External web event ID (`""` in HAR; `UNKNOWN`) | `externalWebEventsId` |
| `shared_link` | Shared meeting/material link (`""` in HAR; `UNKNOWN`) | `sharedLink` |
| `shared_status` | Material/link shared status (`""` in HAR; `UNKNOWN`) | `sharedStatus` |
| `guest_lecture_description` | Guest lecture note (`""` in HAR; `UNKNOWN`) | `guestLecDescription` |

---

## 6. Storage Modes
| Official Mode Name | Persistence Location | Credentials Stored? |
| :--- | :--- | :--- |
| `v1` | Redis (Server-side) | Yes, encrypted via `vault.py` |
| `v2` (Default) | Phone/Browser LocalStorage (Client-side) | Kept on client only, zero server storage |
| `v3` | None (In-memory RAM only) | No, discarded immediately after response |
