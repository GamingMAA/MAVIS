
# ==========================================================
# MAVIS - ORB UI
# Kế thừa phong cách Orb của MIA
#
# Python 3.14
# pywebview + HTML Canvas
# ==========================================================

import ctypes
import json
import threading
import time

import webview


# ==========================================================
# CONFIG
# ==========================================================

WINDOW_WIDTH = 180
WINDOW_HEIGHT = 180

RIGHT_MARGIN = 25
BOTTOM_MARGIN = 25

WINDOW_TITLE = "MAVIS"

ORB_SIZE = 112
PARTICLE_COUNT = 220


# ==========================================================
# WINDOWS
# ==========================================================

GWL_EXSTYLE = -20

WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = -1

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040


# ==========================================================
# HTML
# ==========================================================

HTML = r"""
<!DOCTYPE html>

<html>

<head>

<meta charset="UTF-8">

<meta
    name="viewport"
    content="width=device-width, initial-scale=1.0"
>

<style>

/* ==========================================================
   RESET
   ========================================================== */

html,
body {

    margin: 0;
    padding: 0;

    width: 100%;
    height: 100%;

    overflow: hidden;

    background: transparent !important;
    background-color: transparent !important;

    border: none !important;
    outline: none !important;

    user-select: none;

    pointer-events: none;

}


/* ==========================================================
   ROOT
   ========================================================== */

#mavis-root {

    position: fixed;

    inset: 0;

    width: 100%;
    height: 100%;

    background: transparent !important;
    background-color: transparent !important;

    pointer-events: none;

}


/* ==========================================================
   ORB
   ========================================================== */

#orb-container {

    position: absolute;

    left: 50%;
    top: 50%;

    width: 112px;
    height: 112px;

    transform:
        translate(-50%, -50%);

    pointer-events: none;

}


/* ==========================================================
   SOFT GLOW
   ========================================================== */

#orb-container::before {

    content: "";

    position: absolute;

    left: 50%;
    top: 50%;

    width: 76px;
    height: 76px;

    transform:
        translate(-50%, -50%);

    border-radius: 50%;

    background:

        radial-gradient(

            circle,

            rgba(
                65,
                235,
                255,
                0.72
            ) 0%,

            rgba(
                0,
                155,
                255,
                0.44
            ) 35%,

            rgba(
                70,
                65,
                255,
                0.20
            ) 62%,

            transparent 82%

        );

    filter: blur(11px);

    pointer-events: none;

}


/* ==========================================================
   CANVAS
   ========================================================== */

#orb {

    position: absolute;

    left: 0;
    top: 0;

    width: 112px;
    height: 112px;

    display: block;

    background: transparent !important;

    pointer-events: none;

}


/* ==========================================================
   THINKING RING
   ========================================================== */

#thinking-ring {

    position: absolute;

    left: 50%;
    top: 50%;

    width: 27px;
    height: 27px;

    transform:
        translate(-50%, -50%);

    border-radius: 50%;

    border: 3px solid
        rgba(
            255,
            255,
            255,
            0.16
        );

    border-top-color:
        rgba(
            255,
            255,
            255,
            0.98
        );

    border-right-color:
        rgba(
            65,
            220,
            255,
            0.95
        );

    opacity: 0;

    visibility: hidden;

    pointer-events: none;

}


body.thinking #thinking-ring {

    opacity: 1;

    visibility: visible;

    animation:

        thinking-spin
        0.7s
        linear
        infinite;

}


@keyframes thinking-spin {

    from {

        transform:
            translate(-50%, -50%)
            rotate(0deg);

    }

    to {

        transform:
            translate(-50%, -50%)
            rotate(360deg);

    }

}


/* ==========================================================
   LISTENING
   ========================================================== */

body.listening #orb-container::before {

    animation:

        listening-breathe
        1.25s
        ease-in-out
        infinite;

}


@keyframes listening-breathe {

    0%,
    100% {

        opacity: 0.68;

        transform:
            translate(-50%, -50%)
            scale(0.94);

    }

    50% {

        opacity: 1;

        transform:
            translate(-50%, -50%)
            scale(1.08);

    }

}


/* ==========================================================
   SPEAKING
   ========================================================== */

body.speaking #orb-container::before {

    animation:

        speaking-breathe
        0.45s
        ease-in-out
        infinite
        alternate;

}


@keyframes speaking-breathe {

    from {

        opacity: 0.75;

        transform:
            translate(-50%, -50%)
            scale(0.96);

    }

    to {

        opacity: 1;

        transform:
            translate(-50%, -50%)
            scale(1.15);

    }

}


/* ==========================================================
   WARNING
   ========================================================== */

body.warning #orb-container::before {

    background:

        radial-gradient(

            circle,

            rgba(
                255,
                240,
                125,
                0.82
            ) 0%,

            rgba(
                255,
                200,
                45,
                0.52
            ) 34%,

            rgba(
                255,
                135,
                10,
                0.25
            ) 62%,

            transparent 82%

        );

    animation:

        warning-glow
        1.1s
        ease-in-out
        infinite;

}


@keyframes warning-glow {

    0%,
    100% {

        opacity: 0.72;

        transform:
            translate(-50%, -50%)
            scale(0.94);

    }

    50% {

        opacity: 1;

        transform:
            translate(-50%, -50%)
            scale(1.12);

    }

}


/* ==========================================================
   WARNING MARK
   ========================================================== */

#warning-mark {

    position: absolute;

    left: 50%;
    top: 50%;

    transform:
        translate(-50%, -50%);

    font-family:
        Arial,
        sans-serif;

    font-size: 27px;

    font-weight: 900;

    color:
        rgba(
        255,
        30,
        30,
        1
        );

    opacity: 0;

    pointer-events: none;

}


body.warning #warning-mark {

    opacity: 1;

}

</style>

</head>


<body>

<div id="mavis-root">

    <div id="orb-container">

        <canvas
            id="orb"
            width="224"
            height="224"
        ></canvas>

        <div id="thinking-ring"></div>

        <div id="warning-mark">!</div>

    </div>

</div>


<script>

(function () {

"use strict";


/* ==========================================================
   CANVAS
   ========================================================== */

const canvas =
    document.getElementById("orb");

const ctx =
    canvas.getContext("2d");


const SIZE = 112;

const DPR =
    Math.min(
        window.devicePixelRatio || 1,
        2
    );


canvas.width =
    SIZE * DPR;

canvas.height =
    SIZE * DPR;


ctx.scale(
    DPR,
    DPR
);


const center =
    SIZE / 2;


/* ==========================================================
   PARTICLES
   ========================================================== */

const particles = [];


for (
    let i = 0;
    i < 220;
    i++
) {

    particles.push({

        angle:
            Math.random()
            *
            Math.PI
            *
            2,

        radius:
            30
            +
            Math.random()
            * 20,

        speed:
            0.0015
            +
            Math.random()
            * 0.0035,

        size:
            0.8
            +
            Math.random()
            * 1.55,

        phase:
            Math.random()
            *
            Math.PI
            *
            2,

        colorOffset:
            Math.random()

    });

}


/* ==========================================================
   STATE
   ========================================================== */

let state = "idle";

let animationTime = 0;


/* ==========================================================
   STATE
   ========================================================== */

function setState(newState) {

    state = String(
        newState || "idle"
    ).toLowerCase();


    document.body.classList.remove(

        "listening",
        "thinking",
        "speaking",
        "warning"

    );


    if (
        state === "listening"
    ) {

        document.body.classList.add(
            "listening"
        );

    }

    else if (
        state === "thinking"
    ) {

        document.body.classList.add(
            "thinking"
        );

    }

    else if (
        state === "speaking"
    ) {

        document.body.classList.add(
            "speaking"
        );

    }

    else if (
        state === "warning"
    ) {

        document.body.classList.add(
            "warning"
        );

    }

}


/* ==========================================================
   CORE
   ========================================================== */

function drawCore() {

    let gradient;


    if (
        state !== "warning"
    ) {

        gradient =
            ctx.createRadialGradient(

                center,
                center,
                2,

                center,
                center,
                35

            );


        gradient.addColorStop(

            0,

            "rgba(225,255,255,1)"

        );


        gradient.addColorStop(

            0.18,

            "rgba(70,235,255,0.99)"

        );


        gradient.addColorStop(

            0.42,

            "rgba(0,155,255,0.84)"

        );


        gradient.addColorStop(

            0.70,

            "rgba(55,70,255,0.48)"

        );


        gradient.addColorStop(

            1,

            "rgba(60,20,180,0)"

        );

    }

    else {

        gradient =
            ctx.createRadialGradient(

                center - 2,
                center - 2,
                2,

                center,
                center,
                35

            );


        gradient.addColorStop(

            0,

            "rgba(255,255,240,1)"

        );


        gradient.addColorStop(

            0.18,

            "rgba(255,245,155,1)"

        );


        gradient.addColorStop(

            0.42,

            "rgba(255,218,60,0.96)"

        );


        gradient.addColorStop(

            0.68,

            "rgba(255,172,15,0.64)"

        );


        gradient.addColorStop(

            0.88,

            "rgba(235,105,0,0.30)"

        );


        gradient.addColorStop(

            1,

            "rgba(210,70,0,0)"

        );

    }


    ctx.beginPath();


    ctx.arc(

        center,
        center,
        35,
        0,
        Math.PI * 2

    );


    ctx.fillStyle =
        gradient;


    ctx.fill();

}


/* ==========================================================
   PARTICLES
   ========================================================== */

function drawParticles() {

    for (
        let i = 0;
        i < particles.length;
        i++
    ) {

        const p =
            particles[i];


        p.angle +=
            p.speed;


        let wave =

            Math.sin(

                animationTime * 2.5
                +
                p.phase

            )
            *
            1.8;


        if (
            state === "listening"
        ) {

            wave +=

                Math.sin(

                    animationTime * 5
                    +
                    p.phase

                )
                *
                1.2;

        }


        else if (
            state === "thinking"
        ) {

            wave +=

                Math.sin(

                    animationTime * 8
                    +
                    p.phase

                )
                *
                1.8;

        }


        else if (
            state === "speaking"
        ) {

            wave +=

                Math.sin(

                    animationTime * 12
                    +
                    p.phase

                )
                *
                3.0;

        }


        else if (
            state === "warning"
        ) {

            wave +=

                Math.sin(

                    animationTime * 6
                    +
                    p.phase

                )
                *
                2.2;

        }


        const radius =

            p.radius
            +
            wave;


        const x =

            center
            +
            Math.cos(
                p.angle
            )
            *
            radius;


        const y =

            center
            +
            Math.sin(
                p.angle
            )
            *
            radius;


        /* --------------------------------------------------
           COLOR
           -------------------------------------------------- */

        let hue;

        let saturation = 100;

        let lightness;


        if (
            state === "warning"
        ) {

            const position =

                (
                    i * 37
                    +
                    p.colorOffset * 100

                )
                %
                100;


            if (
                position < 25
            ) {

                hue = 52;
                lightness = 78;

            }

            else if (
                position < 52
            ) {

                hue = 46;
                lightness = 69;

            }

            else if (
                position < 78
            ) {

                hue = 39;
                lightness = 63;

            }

            else {

                hue = 31;
                lightness = 58;

            }

        }

        else {

            const position =

                (
                    i * 17
                    +
                    animationTime * 45

                )
                %
                100;


            hue =
                185
                +
                position;


            lightness = 65;

        }


        /* --------------------------------------------------
           BREATHING
           -------------------------------------------------- */

        const brightness =

            0.78
            +
            Math.sin(

                animationTime * 4
                +
                p.phase

            )
            *
            0.20;


        let alpha = 0.82;


        if (
            state === "speaking"
        ) {

            alpha = 0.94;

        }


        if (
            state === "warning"
        ) {

            alpha = 0.90;

        }


        lightness =

            Math.min(

                88,

                lightness
                *
                brightness

            );


        /* --------------------------------------------------
           PARTICLE
           -------------------------------------------------- */

        ctx.beginPath();


        ctx.arc(

            x,
            y,

            p.size,

            0,
            Math.PI * 2

        );


        ctx.fillStyle =

            `hsla(
                ${hue},
                ${saturation}%,
                ${lightness}%,
                ${alpha}
            )`;


        ctx.shadowBlur =

            state === "warning"
            ? 8
            : 7;


        ctx.shadowColor =

            `hsla(
                ${hue},
                ${saturation}%,
                ${lightness}%,
                0.82
            )`;


        ctx.fill();

    }


    ctx.shadowBlur = 0;

}


/* ==========================================================
   HIGHLIGHT
   ========================================================== */

function drawHighlight() {

    const gradient =

        ctx.createRadialGradient(

            center - 8,
            center - 9,
            1,

            center,
            center,
            22

        );


    if (
        state === "warning"
    ) {

        gradient.addColorStop(

            0,

            "rgba(255,255,255,0.94)"

        );


        gradient.addColorStop(

            0.35,

            "rgba(255,245,170,0.34)"

        );

    }

    else {

        gradient.addColorStop(

            0,

            "rgba(255,255,255,0.85)"

        );


        gradient.addColorStop(

            0.35,

            "rgba(180,250,255,0.28)"

        );

    }


    gradient.addColorStop(

        1,

        "rgba(255,255,255,0)"

    );


    ctx.beginPath();


    ctx.arc(

        center,
        center,
        22,
        0,
        Math.PI * 2

    );


    ctx.fillStyle =
        gradient;


    ctx.fill();

}


/* ==========================================================
   DRAW
   ========================================================== */

function drawOrb() {

    animationTime +=
        0.016;


    ctx.clearRect(

        0,
        0,
        SIZE,
        SIZE

    );


    drawCore();

    drawParticles();

    drawHighlight();


    requestAnimationFrame(
        drawOrb
    );

}


drawOrb();


/* ==========================================================
   PUBLIC API
   ========================================================== */

window.MAVIS_setState =
    function(value) {

        value = String(
            value || ""
        ).toLowerCase();


        if (
            value.includes("warning")
            ||
            value.includes("cảnh báo")
            ||
            value.includes("canh bao")
        ) {

            setState("warning");

            return;

        }


        if (
            value.includes("listen")
            ||
            value.includes("nghe")
        ) {

            setState("listening");

            return;

        }


        if (
            value.includes("thinking")
            ||
            value.includes("suy")
        ) {

            setState("thinking");

            return;

        }


        if (
            value.includes("speaking")
            ||
            value.includes("tra loi")
            ||
            value.includes("trả lời")
        ) {

            setState("speaking");

            return;

        }


        setState("idle");

    };


window.MAVIS_listening =
    function() {

        setState(
            "listening"
        );

    };


window.MAVIS_thinking =
    function(enabled) {

        setState(

            enabled
            ? "thinking"
            : "idle"

        );

    };


window.MAVIS_speaking =
    function() {

        setState(
            "speaking"
        );

    };


window.MAVIS_warning =
    function() {

        setState(
            "warning"
        );

    };


window.MAVIS_idle =
    function() {

        setState(
            "idle"
        );

    };


window.MAVIS_wake =
    function() {

        document
            .getElementById(
                "mavis-root"
            )
            .style.visibility =
            "visible";


        setState(
            "listening"
        );

    };


window.MAVIS_sleep =
    function() {

        document
            .getElementById(
                "mavis-root"
            )
            .style.visibility =
            "hidden";

    };


setState("idle");

})();

</script>

</body>

</html>
"""


# ==========================================================
# MAVIS WINDOW
# ==========================================================

class MAVISOrb:

    def __init__(self):

        self.running = True

        self.window = None


        user32 = ctypes.windll.user32


        screen_width = (

            user32.GetSystemMetrics(0)

        )


        screen_height = (

            user32.GetSystemMetrics(1)

        )


        self.x = max(

            0,

            screen_width
            -
            WINDOW_WIDTH
            -
            RIGHT_MARGIN

        )


        self.y = max(

            0,

            screen_height
            -
            WINDOW_HEIGHT
            -
            BOTTOM_MARGIN

        )


        self.window = webview.create_window(

            WINDOW_TITLE,

            html=HTML,

            width=WINDOW_WIDTH,

            height=WINDOW_HEIGHT,

            x=self.x,

            y=self.y,

            frameless=True,

            transparent=True,

            resizable=False,

            easy_drag=False,

            on_top=True,

            confirm_close=False

        )


    # ======================================================
    # FIND WINDOW
    # ======================================================

    def _find_hwnd(self):

        try:

            user32 = ctypes.windll.user32

            hwnd = None


            def callback(
                current_hwnd,
                lparam
            ):

                nonlocal hwnd


                length = (

                    user32.GetWindowTextLengthW(
                        current_hwnd
                    )

                )


                if length <= 0:

                    return True


                buffer = ctypes.create_unicode_buffer(

                    length + 1

                )


                user32.GetWindowTextW(

                    current_hwnd,

                    buffer,

                    length + 1

                )


                if (

                    buffer.value
                    ==
                    WINDOW_TITLE

                ):

                    hwnd = current_hwnd

                    return False


                return True


            CALLBACK = ctypes.WINFUNCTYPE(

                ctypes.c_bool,

                ctypes.c_void_p,

                ctypes.c_void_p

            )


            callback_func = CALLBACK(callback)


            user32.EnumWindows(

                callback_func,

                0

            )


            return hwnd


        except Exception:

            return None


    # ======================================================
    # WINDOWS CONFIG
    # ======================================================

    def _configure_windows(self):

        try:

            hwnd = self._find_hwnd()


            if not hwnd:

                return


            user32 = ctypes.windll.user32


            style = (

                user32.GetWindowLongW(

                    hwnd,

                    GWL_EXSTYLE

                )

            )


            style |= (

                WS_EX_LAYERED
                |
                WS_EX_TOOLWINDOW
                |
                WS_EX_NOACTIVATE

            )


            user32.SetWindowLongW(

                hwnd,

                GWL_EXSTYLE,

                style

            )


            user32.SetWindowPos(

                hwnd,

                HWND_TOPMOST,

                0,
                0,
                0,
                0,

                SWP_NOSIZE
                |
                SWP_NOMOVE
                |
                SWP_NOACTIVATE
                |
                SWP_SHOWWINDOW

            )


        except Exception as error:

            print(
                "MAVIS Windows:",
                error
            )


    # ======================================================
    # TOPMOST
    # ======================================================

    def _keep_topmost(self):

        while self.running:

            try:

                hwnd = self._find_hwnd()


                if hwnd:

                    ctypes.windll.user32.SetWindowPos(

                        hwnd,

                        HWND_TOPMOST,

                        0,
                        0,
                        0,
                        0,

                        SWP_NOSIZE
                        |
                        SWP_NOMOVE
                        |
                        SWP_NOACTIVATE
                        |
                        SWP_SHOWWINDOW

                    )


            except Exception:

                pass


            time.sleep(1)


    # ======================================================
    # JS
    # ======================================================

    def _run_js(
        self,
        code
    ):

        if not self.window:

            return


        try:

            self.window.evaluate_js(
                code
            )

        except Exception:

            pass


    # ======================================================
    # STATE
    # ======================================================

    def set_state(
        self,
        state
    ):

        self._run_js(

            "window.MAVIS_setState("
            +
            json.dumps(
                str(
                    state or ""
                ),
                ensure_ascii=False
            )
            +
            ");"

        )


    # ======================================================
    # STATES
    # ======================================================

    def idle(self):

        self._run_js(
            "window.MAVIS_idle();"
        )


    def listening(self):

        self._run_js(
            "window.MAVIS_listening();"
        )


    def thinking(
        self,
        enabled=True
    ):

        self._run_js(

            "window.MAVIS_thinking("
            +
            (
                "true"
                if enabled
                else "false"
            )
            +
            ");"

        )


    def speaking(self):

        self._run_js(
            "window.MAVIS_speaking();"
        )


    def warning(self):

        self._run_js(
            "window.MAVIS_warning();"
        )


    def wake(self):

        self._run_js(
            "window.MAVIS_wake();"
        )


    def sleep(self):

        self._run_js(
            "window.MAVIS_sleep();"
        )


    # Compatibility methods

    def update_state(
        self,
        state
    ):

        self.set_state(state)


    def show_warning(
        self,
        message=""
    ):

        self.warning()


    def update_text(
        self,
        text=""
    ):

        self.speaking()


    def show_command(
        self,
        message=""
    ):

        self.speaking()


    def hide_text(self):

        self.idle()


    # ======================================================
    # CLOSE
    # ======================================================

    def close(self):

        self.running = False


        try:

            if self.window:

                self.window.destroy()

        except Exception:

            pass


    # ======================================================
    # RUN
    # ======================================================

    def run(self):

        try:

            def after_start():

                time.sleep(0.25)

                self._configure_windows()


                threading.Thread(

                    target=self._keep_topmost,

                    daemon=True

                ).start()


            webview.start(

                func=after_start,

                debug=False

            )


        except Exception as error:

            print(
                "MAVIS UI:",
                error
            )


        finally:

            self.running = False


# ==========================================================
# TEST
# ==========================================================

if __name__ == "__main__":

    orb = MAVISOrb()


    def test():

        time.sleep(2)

        print("LISTENING")

        orb.listening()


        time.sleep(3)

        print("THINKING")

        orb.thinking(True)


        time.sleep(3)

        print("SPEAKING")

        orb.speaking()


        time.sleep(4)

        print("WARNING")

        orb.warning()


        time.sleep(4)

        print("IDLE")

        orb.idle()


    threading.Thread(

        target=test,

        daemon=True

    ).start()


    orb.run()

