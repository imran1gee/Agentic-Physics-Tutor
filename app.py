"""Launch with: streamlit run app.py"""
import os
from pathlib import Path
import matplotlib.pyplot as plt
import streamlit as st

from tutor_physics import Launch
from tutor_visuals import flight_figure, force_figure, components_figure
from tutor_agent import QUESTIONS, next_question, grade, scripted_reply, claude_reply

st.set_page_config(page_title="Physics Tutor | Projectile Motion",page_icon="🎯",layout="wide")
st.title("Projectile motion lab")
st.caption("Explore forces, motion and acceleration in an interactive lesson.")
with st.sidebar:
    st.header("Launch conditions")
    speed=st.slider("Initial speed (m/s)",0.0,50.0,20.0,0.5)
    angle=st.slider("Launch angle (°)",0,90,30)
    height=st.slider("Initial height (m)",0.0,30.0,0.0,0.5)
    mass=st.slider("Mass (kg)",0.5,10.0,1.0,0.5)
    gravity=st.selectbox("Gravitational acceleration",["Earth (9.81 m/s²)","Moon (1.62 m/s²)","Mars (3.71 m/s²)"])
    g={"Earth (9.81 m/s²)":9.81,"Moon (1.62 m/s²)":1.62,"Mars (3.71 m/s²)":3.71}[gravity]
    st.divider()
    mode=st.radio("Tutor engine",["Offline tutor","Claude tool-use agent"],help="Offline uses deterministic rules and quizzes. Claude mode chooses physics tools dynamically.")
    api_key=None
    if mode=="Claude tool-use agent":
        api_key=os.environ.get("ANTHROPIC_API_KEY") or st.text_input("Anthropic API key",type="password",help="Sent only to Anthropic when you ask a question; not stored by this app.")
        model=st.text_input("Claude model",value=os.environ.get("AGENT_MODEL","claude-haiku-5-5"))
        st.caption("Change the model ID to one available in your account.")
    st.caption("Assumptions: uniform gravity, no air resistance, stationary level ground. The forces shown apply before ground contact.")

launch=Launch(speed,float(angle),height,mass,g)
summary=launch.summary()
verified=launch.verify()
a,b,c,d=st.columns(4)
a.metric("Flight time",f"{launch.duration:.2f} s")
b.metric("Range",f"{summary['range_m']:.2f} m")
c.metric("Maximum height",f"{summary['max_height_m']:.2f} m")
d.metric("Vertical acceleration",f"{-g:.2f} m/s²")

explore,lesson,quiz,tutor=st.tabs(["Explore simulation","Mini lesson","Practice","Ask the tutor"])
with explore:
    if launch.duration>0:
        fraction=st.slider("Flight progress",0,100,50,1,format="%d%%")
        time_s=launch.duration*fraction/100
    else:
        time_s=0.0
        st.info("This launch has zero flight time. Increase angle, speed or height.")
    st.write(f"Time: **{time_s:.2f} s** of {launch.duration:.2f} s")
    left,right=st.columns([2,1])
    with left:
        st.subheader("Trajectory")
        fig=flight_figure(launch,time_s); st.pyplot(fig); plt.close(fig)
        state=launch.state(time_s)
        x,y,v=st.columns(3)
        x.metric("x",f"{state['x_m']:.2f} m")
        y.metric("y",f"{state['y_m']:.2f} m")
        v.metric("Vertical velocity",f"{state['vy_m_s']:.2f} m/s")
    with right:
        st.subheader("Free-body diagram")
        fig=force_figure(launch); st.pyplot(fig); plt.close(fig)
        st.latex(r"\vec F=(0,-mg)")
        st.latex(r"\vec a=(0,-g)")
        st.write("Only gravity acts on the ball in free flight. The velocity arrow is not a force.")
    st.subheader("Velocity components")
    fig=components_figure(launch,time_s); st.pyplot(fig); plt.close(fig)
    with st.expander("Verify the calculated motion"):
        st.write("Independent landing, energy conservation, and apex checks.")
        st.success("All three checks passed.") if verified["ok"] else st.error("A physics consistency check failed.")
        st.json(verified)

with lesson:
    st.subheader("1. Identify the force")
    st.write("Once the projectile leaves the launcher, gravity is the only force in our idealized model. The force points downward, even while the ball travels upward.")
    st.latex(r"F_x=0,\quad F_y=-mg\quad\Rightarrow\quad a_x=0,\ a_y=-g")
    st.subheader("2. Resolve the initial velocity")
    st.latex(r"v_{0x}=v_0\cos\theta,\quad v_{0y}=v_0\sin\theta")
    st.write(f"Your launch has horizontal velocity {launch.vx:.2f} m/s and initial vertical velocity {launch.vy:.2f} m/s.")
    st.subheader("3. Predict the motion")
    st.latex(r"x(t)=v_{0x}t,\qquad y(t)=y_0+v_{0y}t-\frac12gt^2")
    st.latex(r"v_x(t)=v_{0x},\qquad v_y(t)=v_{0y}-gt")
    st.write("The ball lands when its height returns to zero. At the apex, its vertical velocity is zero, not its acceleration.")
    st.latex(r"T=\frac{v_{0y}+\sqrt{v_{0y}^2+2gy_0}}{g},\qquad R=v_{0x}T")
    st.write("Try doubling the mass, then changing the launch angle. Which change affects the range?")
    st.subheader("Watch: gravity throughout flight")
    video=Path(__file__).parent/"media"/"projectile_lesson.mp4"
    if video.exists():
        st.video(str(video))
        st.caption("Original silent, captioned animation: 20 m/s at 30°, Earth gravity. Change the simulation controls to explore your own case.")
    else:
        st.info("Animation not found. Generate it using python make_video.py.")

with quiz:
    st.subheader("Check your understanding")
    if "mastery" not in st.session_state: st.session_state.mastery={}
    if "attempts" not in st.session_state: st.session_state.attempts=0
    if st.button("Restart practice"):
        st.session_state.mastery={}
        st.session_state.attempts=0
        st.session_state.pop("feedback",None)
        st.rerun()
    mastered=sum(st.session_state.mastery.values())
    st.progress(mastered/len(QUESTIONS),text=f"{mastered} of {len(QUESTIONS)} concepts mastered")
    if "feedback" in st.session_state:
        feedback=st.session_state.feedback
        if feedback["correct"]: st.success(feedback["feedback"])
        else: st.warning(feedback["feedback"]+" Try again.")
        with st.expander("Evidence behind this feedback"):
            st.json({"tool":feedback["tool"],"result":feedback["evidence"]})
    question=next_question(st.session_state.mastery)
    if question:
        choice=st.radio(question["prompt"],range(len(question["options"])),format_func=lambda i:question["options"][i],index=None,key=f"question_{question['id']}_{st.session_state.attempts}")
        if st.button("Check answer",disabled=choice is None,type="primary"):
            result=grade(launch,question,choice)
            st.session_state.mastery[question["id"]]=result["correct"]
            st.session_state.feedback=result
            st.session_state.attempts+=1
            st.rerun()
    else:
        st.success(f"All concepts mastered in {st.session_state.attempts} attempts. Try a different planet and explain what changes.")
    st.caption("The practice policy revisits an incorrectly answered concept before advancing.")

with tutor:
    st.subheader("Ask a physics question")
    st.write("Ask about the current launch. Try “What is the range?”, “Why is acceleration downward?” or “What is the velocity now?”")
    question=st.text_input("Your question",placeholder="Why does horizontal velocity stay constant?",max_chars=2000)
    if st.button("Ask tutor",type="primary",disabled=not question.strip()):
        with st.spinner("Checking the physics..."):
            try:
                if mode=="Claude tool-use agent":
                    if not api_key:
                        st.warning("Provide an API key or select the offline tutor.")
                        st.stop()
                    import anthropic
                    answer,trace=claude_reply(launch,question,anthropic.Anthropic(api_key=api_key),model,time_s)
                else:
                    answer,trace=scripted_reply(launch,question,time_s)
                st.session_state["reply"]={"answer":answer,"trace":trace,"scenario":repr(launch),"time":time_s,"mode":mode}
            except ImportError:
                st.error("Install the optional anthropic package to use Claude.")
            except Exception:
                st.error("The model request failed. Check the API key, model ID, and connection, or use offline mode.")
    reply=st.session_state.get("reply")
    if reply and reply["scenario"]==repr(launch) and reply["time"]==time_s and reply["mode"]==mode:
        st.markdown(reply["answer"])
        with st.expander("Tool execution trace",expanded=True):
            if reply["trace"]: st.json(reply["trace"])
            else: st.caption("No scientific tool was called for this question.")
    st.caption("Offline uses transparent routing; Claude responses are model-generated and may still contain errors. Inspect the tool trace.")
