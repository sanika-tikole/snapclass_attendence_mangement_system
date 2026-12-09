# SnapClass 
<div align='center'>
    
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://snapclasss-attendences-system.streamlit.app/)

</div>
SnapClass is a Streamlit attendance app for teachers and students. Teachers can manage subjects and record attendance from classroom photos or audio. Students can create a face profile, sign in with the camera, and enroll in subjects using a code or a shared link.

## Features

- Teacher registration and username/password login.
- Subject creation, class sharing, and student enrollment.
- Student profile registration with a face embedding and optional voice embedding.
- Face-based student login.
- Face attendance from uploaded or captured classroom photos.
- Voice attendance from a classroom audio recording.
- Attendance review before saving results.
- Student attendance summaries and teacher attendance records.
- Supabase-backed storage.

## Architecture

The app is organized into Streamlit screens, reusable dialog and card components, AI pipelines, and Supabase data-access helpers.

```mermaid
flowchart TD
    Browser["Teacher or student browser"] --> App["app.py<br/>Session router"]
    App --> Home["home_screen.py"]
    App --> Teacher["teacher_screen.py"]
    App --> Student["student_screen.py"]
    App --> AutoEnroll["dialog_auto_enroll.py<br/>Join-code flow"]

    Teacher --> TeacherUI["Subject, photo,<br/>voice and result dialogs"]
    Student --> StudentUI["Subject cards<br/>and enrollment dialog"]

    TeacherUI --> Face["face_pipeline.py<br/>dlib embeddings + SVC"]
    TeacherUI --> Voice["voice_pipeline.py<br/>librosa + Resemblyzer"]
    Student --> Face

    TeacherUI --> DB["database/db.py<br/>Supabase data access"]
    StudentUI --> DB
    AutoEnroll --> DB
    Face --> DB
    Voice --> VoiceDialog["dialog_voice_attendance.py"]
    VoiceDialog --> DB
    DB --> Supabase[("Supabase<br/>teachers, students, subjects,<br/>subject_students, attendance_logs")]

    Style["ui/base_layout.py<br/>Shared styling"] -.-> Home
    Style -.-> Teacher
    Style -.-> Student

    classDef entry fill:#DBEAFE,stroke:#2563EB,color:#111827,stroke-width:2px;
    classDef screen fill:#EDE9FE,stroke:#7C3AED,color:#111827,stroke-width:2px;
    classDef component fill:#FEF3C7,stroke:#D97706,color:#111827;
    classDef pipeline fill:#D1FAE5,stroke:#059669,color:#111827,stroke-width:2px;
    classDef data fill:#FCE7F3,stroke:#DB2777,color:#111827,stroke-width:2px;
    classDef styling fill:#E5E7EB,stroke:#4B5563,color:#111827;

    class Browser,App entry;
    class Home,Teacher,Student screen;
    class AutoEnroll,TeacherUI,StudentUI,VoiceDialog component;
    class Face,Voice pipeline;
    class DB,Supabase data;
    class Style styling;
```

### Main modules

| Path | Responsibility |
| --- | --- |
| `app.py` | Routes between home, teacher, and student screens using Streamlit session state; handles join-code links. |
| `src/screen/home_screen.py` | Entry screen for choosing the student or teacher portal. |
| `src/screen/teacher_screen.py` | Teacher login/registration, subject management, face and voice attendance, and attendance records. |
| `src/screen/student_screen.py` | Camera login, student registration, enrolled subjects, and attendance summaries. |
| `src/components/` | Reusable subject cards and dialogs for enrollment, sharing, photo capture, voice attendance, and result review. |
| `src/pipelines/face_pipeline.py` | Creates face embeddings and identifies candidate students. |
| `src/pipelines/voice_pipeline.py` | Creates voice embeddings and matches speakers against enrolled voice profiles. |
| `src/database/db.py` | Supabase CRUD helpers for teachers, students, subjects, enrollments, and attendance. |
| `src/database/config.py` | Creates the Supabase client from Streamlit secrets. |
| `src/ui/base_layout.py` | Shared page backgrounds, typography, and widget styling. |

## Workflows

### Student access, registration, and enrollment

```mermaid
flowchart TD
    Start["Open SnapClass"] --> Portal["Choose Student Portal"]
    Portal --> Camera["Capture face with camera"]
    Camera --> Recognized{"Known face?"}
    Recognized -- Yes --> Dashboard["Student dashboard"]
    Recognized -- No --> Register["Enter name and save face profile"]
    Register --> OptionalVoice["Optionally record voice profile"]
    OptionalVoice --> Dashboard

    Dashboard --> Enroll{"How to enroll"}
    Enroll -- "Enter subject code" --> Check["Look up subject and check enrollment"]
    Enroll -- "Open shared join link" --> Join["Read join-code and request student login"]
    Join --> LoggedIn{"Student logged in?"}
    LoggedIn -- No --> Camera
    LoggedIn -- Yes --> Check
    Check --> Already{"Already enrolled?"}
    Already -- Yes --> Existing["Show already-enrolled message"]
    Already -- No --> SaveEnroll["Insert subject_students enrollment"]
    SaveEnroll --> Dashboard

    classDef action fill:#DBEAFE,stroke:#2563EB,color:#111827;
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#111827;
    classDef success fill:#D1FAE5,stroke:#059669,color:#111827;
    classDef storage fill:#FCE7F3,stroke:#DB2777,color:#111827;

    class Start,Portal,Camera,Register,OptionalVoice,Dashboard,Join action;
    class Recognized,Enroll,LoggedIn,Already decision;
    class Existing success;
    class Check,SaveEnroll storage;
```

### Teacher attendance

```mermaid
flowchart TD
    Teacher["Teacher login"] --> Subject["Select a subject"]
    Subject --> Mode{"Attendance method"}

    Mode -- Photos --> Capture["Capture or upload classroom photos"]
    Capture --> FaceEmbed["Detect faces and calculate embeddings"]
    FaceEmbed --> FaceMatch["Classify candidate student IDs<br/>and check embedding distance"]
    FaceMatch --> Roster["Compare with the subject roster"]

    Mode -- Voice --> Audio["Record classroom audio"]
    Audio --> Segments["Split audio and calculate voice embeddings"]
    Segments --> VoiceMatch["Match speakers to enrolled voice profiles"]
    VoiceMatch --> Roster

    Roster --> Review["Review present/absent results"]
    Review --> Confirm{"Confirm and save?"}
    Confirm -- Yes --> Logs[("Insert attendance_logs")]
    Confirm -- No --> Discard["Discard results"]
    Logs --> Records["Attendance records and student summaries"]

    classDef action fill:#DBEAFE,stroke:#2563EB,color:#111827;
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#111827;
    classDef ai fill:#D1FAE5,stroke:#059669,color:#111827,stroke-width:2px;
    classDef data fill:#FCE7F3,stroke:#DB2777,color:#111827,stroke-width:2px;
    classDef result fill:#EDE9FE,stroke:#7C3AED,color:#111827;

    class Teacher,Subject,Capture,Audio,Review,Discard action;
    class Mode,Confirm decision;
    class FaceEmbed,FaceMatch,Segments,VoiceMatch ai;
    class Roster,Logs data;
    class Records result;
```

## Data model

The application uses these Supabase tables:

| Table | Purpose |
| --- | --- |
| `teachers` | Teacher usernames, password hashes, and names. |
| `students` | Student names and face/optional voice embeddings. |
| `subjects` | Subject code, name, section, and owning teacher. |
| `subject_students` | Enrollment relationship between students and subjects. |
| `attendance_logs` | Per-student attendance status, subject, and timestamp. |

## Setup

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Configure the following values in Streamlit secrets for your local or hosted environment:

   ```toml
   SUPABASE_URL = "your-supabase-project-url"
   SUPABASE_KEY = "your-supabase-key"
   ```

   Never commit real credentials to source control.

5. Start the app from the project root:

   ```powershell
   streamlit run app.py
   ```

`check_libraries.py` can be used to check whether the main Python dependencies import successfully.

## Notes

- Subject codes are looked up exactly as stored in Supabase; use the same capitalization when entering a code or opening a join link.
- Camera access is required for face login and photo attendance.
- Voice attendance requires enrolled students to have voice profiles.
- Attendance results are reviewed before they are written to `attendance_logs`.
