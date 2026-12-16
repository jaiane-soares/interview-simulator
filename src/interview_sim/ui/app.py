"""UI Streamlit do MVP. Rode com: uv run streamlit run src/interview_sim/ui/app.py"""

import streamlit as st

from interview_sim.graph import InterviewSession
from interview_sim.schemas import FinalFeedback, InterviewConfig, Level, Persona

st.set_page_config(page_title="Simulador de Entrevista", page_icon="🎤")
st.title("🎤 Simulador de Entrevista")


def render_feedback(fb: FinalFeedback) -> None:
    st.header(f"Nota geral: {fb.overall_score:.1f} / 5")
    st.write(fb.summary)
    st.subheader("Competências")
    for comp in fb.competencies:
        with st.expander(f"{comp.name}: {comp.score}/5"):
            for quote in comp.evidence:
                st.markdown(f"- {quote}")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Pontos fortes")
        for strength in fb.strengths:
            st.markdown(f"- {strength}")
    with col2:
        st.subheader("A melhorar")
        for improvement in fb.improvements:
            st.markdown(f"- {improvement}")
    st.subheader("Plano de estudo")
    for item in fb.study_plan:
        st.markdown(f"- **{item.topic}**: {item.action}")


session: InterviewSession | None = st.session_state.get("session")

if session is None:
    st.warning(
        "O nível gratuito do Gemini pode usar as entradas para melhorar os produtos do Google. "
        "Não envie dados pessoais, confidenciais ou sensíveis; use dados fictícios ou anonimizados."
    )
    with st.form("config"):
        role = st.text_input("Cargo", "Engenheiro de IA")
        level = st.selectbox("Nível", [lv.value for lv in Level], index=1)
        persona = st.selectbox("Persona do entrevistador", [p.value for p in Persona])
        job = st.text_area("Descrição da vaga (opcional)")
        resume = st.text_area("Currículo (opcional)")
        n = st.slider("Número de perguntas", 1, 10, 5)
        privacy_acknowledged = st.checkbox(
            "Confirmo que não enviarei dados pessoais, confidenciais ou sensíveis."
        )
        submitted = st.form_submit_button("Começar entrevista")
    if submitted:
        if not privacy_acknowledged:
            st.error("Confirme a orientação de privacidade antes de iniciar.")
        else:
            config = InterviewConfig(
                role=role,
                level=Level(level),
                persona=Persona(persona),
                job_description=job,
                resume=resume,
                max_questions=n,
            )
            session = InterviewSession(config)
            with st.spinner("Preparando a entrevista..."):
                session.start()
            st.session_state["session"] = session
            st.rerun()
else:
    for turn in session.transcript:
        with st.chat_message("assistant" if turn.role == "interviewer" else "user"):
            st.write(turn.content)

    if session.finished and session.feedback is not None:
        render_feedback(session.feedback)
        if st.button("Nova entrevista"):
            del st.session_state["session"]
            st.rerun()
    elif reply := st.chat_input("Sua resposta"):
        with st.spinner("Pensando..."):
            session.answer(reply)
        st.rerun()
