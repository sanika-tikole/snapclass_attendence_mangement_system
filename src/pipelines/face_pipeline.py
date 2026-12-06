import dlib
import numpy as np
import face_recognition_models
from sklearn.svm import SVC
import streamlit as st
from src.database.db import get_all_students


@st.cache_resource
def load_dlib_models():
    # Keep the detector and model weights in memory; loading them on every Streamlit rerun is expensive.
    detector = dlib.get_frontal_face_detector()

    sp = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )

    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )

    return detector, sp, facerec


def get_face_embeddings(image_np):
    detector, sp, facerec = load_dlib_models()
    # Upsampling once helps detect smaller faces while keeping inference cost bounded.
    faces = detector(image_np, 1)

    encodings = []

    for face in faces:
        # Convert each detected face rectangle into landmarks, then into a numeric face descriptor.
        shape = sp(image_np, face)
        face_descriptor = facerec.compute_face_descriptor(image_np, shape, 1)

        # Keep descriptors as NumPy arrays for the distance comparison during matching.
        encodings.append(np.array(face_descriptor))

    return encodings


@st.cache_resource
def get_trained_model():
    x = []
    y = []

    student_db = get_all_students()

    if not student_db:
        return None

    for student in student_db:
        embedding = student.get("face_embedding")

        if embedding:
            # Keep each embedding paired with its student ID at the same list index.
            x.append(np.array(embedding))
            y.append(student.get("student_id"))

    if len(x) == 0:
        return None

    clf = SVC(kernel="linear", probability=True, class_weight="balanced")

    try:
        clf.fit(x, y)
    except ValueError:
        # SVC needs multiple classes; prediction uses the sole student directly when only one exists.
        pass

    return {
        "clf": clf,
        "x": x,
        "y": y
    }


def train_classifier():
    st.cache_resource.clear()
    model_data = get_trained_model()
    return bool(model_data)


def predict_attendance(class_image_np):
    encodings = get_face_embeddings(class_image_np)

    detected_student = {}

    model_data = get_trained_model()

    if not model_data:
        # No saved face profiles means there is no candidate to compare with the detected faces.
        return detected_student, [], len(encodings)

    clf = model_data["clf"]
    x = model_data["x"]
    y = model_data["y"]

    all_students = sorted(list(set(y)))

    for encoding in encodings:
        if len(all_students) >= 2:
            # SVC expects a batch, so wrap this one face descriptor in a one-row list.
            predicted_id = int(clf.predict([encoding])[0])
        else:
            # A one-class SVC cannot be fitted; use the only available student as the candidate.
            predicted_id = int(all_students[0])

        # Classify first, then reject weak matches using distance to that student's saved descriptor.
        student_embedding = x[y.index(predicted_id)]

        best_match_score = np.linalg.norm(student_embedding - encoding)
        # Face descriptors that are farther apart than this are treated as unknown.
        resemblance_threshold = 0.6

        if best_match_score <= resemblance_threshold:
            detected_student[predicted_id] = True

    return detected_student, all_students, len(encodings)
