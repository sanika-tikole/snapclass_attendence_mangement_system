import streamlit as st
from src.components.subject_card import subject_card
from src.ui.base_layout import style_auth_screen, style_background_dashboard, style_base_layout
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from PIL import Image
import numpy as np
from src.pipelines.face_pipeline import predict_attendance
from src.database.db import get_all_students ,create_student,get_student_subjects, get_student_attendance ,unenroll_student_to_subject
from src.pipelines.face_pipeline import get_face_embeddings
from src.pipelines.voice_pipeline import get_voice_embedding
import time
from src.components.dialog_enroll import enroll_dialog


def student_dashboard():
    student_data = st.session_state.student_data
    student_id = student_data['student_id']
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        st.subheader(f"""Welcome, {student_data['name']} """)
        if st.button("Logout", type='secondary', key='loginbackbtn', shortcut="control+backspace"):
            st.session_state['is_logged_in'] = False
            del st.session_state.student_data 
            st.rerun()


    st.space()

    c1, c2 =st.columns(2)
    with c1:
        st.header('Your Enrolled Subjects')
    with c2:
        if st.button('Enroll in Subject', type='primary', width='stretch'):
            enroll_dialog()

    with st.spinner('Loading enrolled subjects...'):
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)

    # Aggregate individual attendance rows into totals used by each subject card.
    stats_map = {}

    for log in logs:
        sid = log['subject_id']

        if sid not in stats_map:
            stats_map[sid] = {"total":0, "attended": 0}

        stats_map[sid]['total'] +=1

        if log.get('is_present'):
            stats_map[sid]['attended'] += 1


    cols = st.columns(2)
    for i, sub_node in enumerate(subjects):
        sub = sub_node['subjects']
        sid = sub['subject_id']


        stats = stats_map.get(sid,{"total":0, "attended": 0} )
        def unenroll_button():
                if st.button("Unenroll from tihs course", type='tertiary', width='stretch', icon=':material/delete_forever:'):
                    unenroll_student_to_subject(student_id, sid)
                    st.toast(f"Unenrolled from {sub['name']} successfully!")
                    st.rerun()

        with cols[i % 2]:

            subject_card(
                name = sub['name'],
                code =sub['subject_code'],
                section = sub['section'],
                stats = [
                    ('📅', 'Total', stats['total']),
                    ('✅', 'Attended', stats['attended']),
                ],
                footer_callback=unenroll_button
            )

    st.divider()

    footer_dashboard()

def student_screen():

    style_background_dashboard()
    style_base_layout()
    style_auth_screen()

    if 'student_data' in st.session_state:
        student_dashboard()
        return
    c1,c2=st.columns(2 , vertical_alignment='center',gap='large')
    with c1:
        header_dashboard()
    with c2:
         if st.button("Go back to Home",type='secondary'):
             st.session_state.login_type = None
             st.rerun()

    st.header("Student Login",text_alignment='center')
    st.space()
    show_registration=False
    photo_source=st.camera_input('position your face in the center')
    if photo_source:
        img=np.array(Image.open(photo_source))
        with st.spinner("AI is scanning..."):
            detected,all_ids , num_faces=predict_attendance(img)

            if num_faces==0:
                st.warning('face not found')
            elif num_faces>1:
                st.warning('multiple faces detected')
            else:
                if detected:
                    # The face pipeline returns IDs; load the matching profile for the session.
                    student_id=list(detected.keys())[0]
                    all_students=get_all_students()
                    student=next((s for s in all_students if s['student_id']==student_id),None)

                    if student:
                        st.session_state.is_logged_in=True
                        st.session_state.user_role='student'
                        st.session_state.student_data = student
                        st.toast(f"welcome back {student['name']}")
                        time.sleep(1)
                        st.rerun()
                else:
                    # Registration is offered only after exactly one face was detected but not matched.
                    st.warning('face not recognized you might be new student')
                    show_registration=True
    if show_registration:
        with st.container(border=True):
            st.header('Register new profile')
            new_name=st.text_input('Enter your name',placeholder='E.g John Doe')

        st.subheader('optional : voice Enrollment')
        st.info('enroll your for voice only attendance')

        audio_data=None
        try:
            audio_data=st.audio_input('record your voice pharse like I am present, my name is john')
        except Exception as e:
            st.warning('audio input not supported falied')

        if st.button('create Account',type='primary'):
            if new_name.strip():
                with st.spinner('creating profile'):
                    img=np.array(Image.open(photo_source))
                    encodings=get_face_embeddings(img)
                    if encodings:
                        face_emb=encodings[0].tolist()
                        voice_emb=None
                        if audio_data:
                            # Voice is optional; when recorded, store its embedding with the new profile.
                            voice_emb=get_voice_embedding(audio_data.read())

                        response_data=create_student(new_name.strip(),face_embedding=face_emb,voice_embedding=voice_emb)

                        if response_data:
                            st.session_state.is_logged_in=True
                            st.session_state.user_role='student'
                            st.session_state.student_data = response_data[0]
                            st.toast(f'profile created hi {new_name}')
                            time.sleep(1)
                            st.rerun()

                    else:
                        st.error('could not find your face feature')



            else:
                st.warning('Please enter your name.')
    footer_dashboard()
