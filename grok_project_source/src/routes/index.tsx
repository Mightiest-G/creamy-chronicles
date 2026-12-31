import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState, type ButtonHTMLAttributes, type MouseEventHandler } from "react";
import { Crosshair, Hourglass, MessageSquare, Pause, Play, RotateCcw, Shield, Tent } from "lucide-react";
import type { RidgeHud } from "@/game-ridge";
import { loadRidge } from "@/load-ridge";

export const Route = createFileRoute("/")({ component: Home });

type Hud = RidgeHud;

const INITIAL: Hud = {
  mode: "brief",
  status: "Laying the evening map…",
  error: false,
  loyalty: 0,
  partner: false,
  hp: 100,
  maxHp: 100,
  low: false,
  turn: "Evening brief",
  log: [],
  pct: null,
  worn: false,
  canAct: false,
  canWait: false,
  canReset: false,
  resetQueued: false,
  canCamp: false,
  campQueued: false,
  canHub: false,
  pendingAmbush: false,
  ready: false,
  paused: false,
  deploying: false,
  ended: "none",
  campKit: "underwear",
  campKitTarget: "underwear",
  campKitCount: 0,
  mayaHp: 80,
  mayaMax: 80,
  biancaHp: 75,
  biancaMax: 75,
  lunaHp: 70,
  lunaMax: 70,
  cursor: null,
  announce: "",
};

type Game = {
  dispose: () => void;
  talk: () => void;
  deploy: () => void;
  ambushAction: () => void;
  hold: () => void;
  reset: () => void;
  camp: () => void;
  togglePause: () => void;
  swapKit: () => void;
  cancelDeploy: () => void;
};

function Home() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const gameRef = useRef<Game | null>(null);
  const [hud, setHud] = useState<Hud>(INITIAL);

  useEffect(() => {
    if (import.meta.env.PROD && "serviceWorker" in navigator) {
      navigator.serviceWorker
        .register("/sw.js", { updateViaCache: "none" })
        .then((reg) => reg.update())
        .catch((err: unknown) => console.error("Service worker registration failed", err));
    }
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    let dead = false;
    let game: Game | null = null;
    void loadRidge((attempt, attempts) => {
        if (!dead) {
          setHud((h) => ({ ...h, status: `Game download hiccup — trying again (${attempt} of ${attempts})…` }));
        }
      })
      .then((mod) => {
        if (dead || !canvasRef.current) return;
        game = new mod.RidgeGame(canvasRef.current, (next) => {
          if (!dead) setHud(next);
        });
        gameRef.current = game;
      })
      .catch((err: unknown) => {
        console.error(err);
        if (!dead) {
          setHud((h) => ({ ...h, error: true, status: "Game failed to start after 3 tries — check your connection and reload the page." }));
        }
      });
    return () => {
      dead = true;
      game?.dispose();
      gameRef.current = null;
    };
  }, []);

  const overlayOpen = hud.ended !== "none" || hud.paused;
  const overlayRef = useRef<HTMLDivElement>(null);
  const wasOverlayRef = useRef(false);
  useEffect(() => {
    // Round 14: audio buttons leaked into Tab behind the modal. The
    // pause/ended dialog is aria-modal, so the audio row (z-50, outside
    // the dialog) goes inert while it is open, like title/loading.
    const audio = document.querySelector<HTMLElement>("[data-creamy-audio]");
    if (audio && overlayOpen) audio.inert = true;
    if (overlayOpen) {
      wasOverlayRef.current = true;
      overlayRef.current?.querySelector<HTMLButtonElement>("button:not(:disabled)")?.focus({ preventScroll: true });
      const trap = (e: KeyboardEvent) => {
        if (e.key !== "Tab" || !overlayRef.current) return;
        const btns = [...overlayRef.current.querySelectorAll<HTMLButtonElement>("button:not(:disabled)")];
        if (!btns.length) return;
        const first = btns[0];
        const last = btns[btns.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      };
      document.addEventListener("keydown", trap, true);
      return () => document.removeEventListener("keydown", trap, true);
    }
    if (wasOverlayRef.current) {
      wasOverlayRef.current = false;
      // Free the audio row again unless title/loading still owns inert.
      const audioEl = document.querySelector<HTMLElement>("[data-creamy-audio]");
      const modalBehind = [...document.querySelectorAll<HTMLElement>('[aria-label="Loading Creamy Chronicles"], [aria-label^="Creamy Chronicles title screen"]')].some(
        (el) => el.getClientRects().length > 0,
      );
      if (audioEl && !modalBehind) audioEl.inert = false;
      // Overlay unmounted (resume/camp/reset): focus would fall to <body>.
      if (!document.activeElement || document.activeElement === document.body) {
        document.querySelector("canvas")?.focus({ preventScroll: true });
      }
    }
  }, [overlayOpen, hud.ended]);

  // Focus BODY loss (round 12): a keyboard-activated HUD button that
  // disables itself (Hold, Deploy while kits load) or unmounts drops
  // focus to <body>, where game keys still work but screen-reader and
  // Tab order restart from the top. Hand it to the canvas instead.
  // Brief mode is excluded: the title/loading dialogs own focus there.
  useEffect(() => {
    // Round 17b: deploying no longer excluded — the main-inert check
    // below keeps this from fighting the loading dialog, and when the
    // HUD (not the dialog) owns deploy, a self-disabling Deploy button
    // must not strand focus on <body> for the whole kit wait.
    if (hud.mode === "brief" || overlayOpen) return;
    if (!document.activeElement || document.activeElement === document.body) {
      const canvas = document.querySelector("canvas");
      // Round 14: during loading the whole <main> is inert; focusing
      // the canvas inside it left focus on <body> behind the dialog,
      // which owns focus until it hides and hands it to the canvas.
      const main = document.querySelector("main");
      if (canvas && !canvas.inert && !main?.inert) canvas.focus({ preventScroll: true });
    }
  }, [hud, overlayOpen]);

  const pauseTap = useTapGate((e) => {
    gameRef.current?.togglePause();
    if (e.detail > 0) e.currentTarget.blur();
  });
  const title = hud.mode === "brief" ? "Forest Ridge · Evening brief" : hud.mode === "hub" ? "Forest Ridge · Camp" : "Forest Ridge";
  // Round 18 HUD: max/pct were rendered raw — a NaN/0 max from a
  // half-loaded save showed "NaN" in the panel and an invalid
  // progressbar (valuemax 0/NaN, width NaN%). Sanitize at display;
  // the ridge emit stays untouched.
  const safeMax = (max: number, fallback: number) =>
    Number.isFinite(max) && max > 0 ? Math.floor(max) : fallback;
  const maxShown = safeMax(hud.maxHp, INITIAL.maxHp);
  const mayaMaxShown = safeMax(hud.mayaMax, INITIAL.mayaMax);
  const biancaMaxShown = safeMax(hud.biancaMax, INITIAL.biancaMax);
  const lunaMaxShown = safeMax(hud.lunaMax, INITIAL.lunaMax);
  const clampHp = (hp: number, max: number) => Math.max(0, Math.min(max, Number.isFinite(hp) ? Math.floor(hp) : 0));
  const hpShown = clampHp(hud.hp, maxShown);
  const mayaShown = clampHp(hud.mayaHp, mayaMaxShown);
  const biancaShown = clampHp(hud.biancaHp, biancaMaxShown);
  const lunaShown = clampHp(hud.lunaHp, lunaMaxShown);
  const pctShown = hud.pct !== null && Number.isFinite(hud.pct) ? Math.max(0, Math.min(100, Math.round(hud.pct))) : null;
  const loyaltyShown = Math.max(0, Math.min(9999, Math.floor(hud.loyalty) || 0));

  return (
    <>
      {/* Round 17 SR fallback: the live region lives OUTSIDE <main>,
          which goes inert under the title/loading/deploy dialogs —
          inside, screen readers heard nothing while kits loaded. */}
      <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
        {hud.announce}
      </p>
    <main className="relative h-dvh w-full overflow-hidden bg-bg text-fg">
      <canvas
        ref={canvasRef}
        inert={overlayOpen}
        tabIndex={0}
        role="application"
        aria-label="Creamy Chronicles tactics board at Forest Ridge. Tap a tile to move or fire, drag to orbit, pinch to zoom, and use the on-screen buttons to act. Arrow keys or W A S D choose a tile, Enter confirms, B sets an ambush, H holds, C returns to camp, R resets, Escape pauses. In camp, T talks, K swaps camp clothes and field kit, G deploys."
        className="absolute inset-0 h-full w-full touch-none"
      />
      {/* Bottom padding reserves the fixed audio row (44px + gap) so it never overlaps the HUD panel. */}
      <div inert={overlayOpen} style={{ paddingTop: "max(0.75rem, env(safe-area-inset-top))", paddingRight: "max(0.75rem, env(safe-area-inset-right))", paddingBottom: "calc(max(0.75rem, env(safe-area-inset-bottom)) + 3.5rem)", paddingLeft: "max(0.75rem, env(safe-area-inset-left))" }} className="pointer-events-none absolute inset-0 z-10 flex flex-col justify-between gap-3 [@media(orientation:landscape)_and_(max-height:560px)]:flex-row [@media(orientation:landscape)_and_(max-height:560px)]:items-start">
        <div className="flex w-full items-start justify-between gap-3 [@media(orientation:landscape)_and_(max-height:560px)]:max-w-[15rem] [@media(orientation:landscape)_and_(max-height:560px)]:flex-col">
          <div className="pointer-events-auto flex max-w-[16rem] items-center gap-2 rounded-xl border border-line bg-surface/90 px-3 py-2 backdrop-blur-sm">
            <div className="min-w-0">
              <p className="font-display text-xl leading-none text-accent">Creamy Chronicles</p>
              <p className="mt-1 text-sm text-muted">{title}</p>
            </div>
            {hud.mode !== "brief" && hud.ended === "none" && (
              <button
                type="button"
                aria-label="Pause"
                aria-pressed={hud.paused}
                disabled={hud.deploying}
                {...pauseTap}
                className={`inline-flex size-11 shrink-0 items-center justify-center rounded-lg border text-fg hover:border-accent hover:text-accent ${hud.paused ? "border-accent bg-accent/25 shadow-[inset_0_0_0_2px_var(--color-accent)]" : "border-line bg-bg/70"}`}
              >
                <Pause className="size-4" aria-hidden />
              </button>
            )}
          </div>
          <p
            className={`pointer-events-auto min-w-0 max-w-xs rounded-xl break-words border border-line bg-surface/90 px-3 py-2 text-sm backdrop-blur-sm ${hud.error ? "text-danger" : "text-muted"}`}
          >
            {hud.status}
          </p>
        </div>
        {hud.mode !== "brief" && (
          <section
            data-hud
            className="pointer-events-auto max-h-[32vh] w-full max-w-md overflow-auto rounded-xl border border-line bg-surface/95 p-3 backdrop-blur-sm [@media(orientation:landscape)_and_(max-height:560px)]:max-h-[calc(100dvh-5.5rem)] [@media(orientation:landscape)_and_(max-height:560px)]:w-[min(46vw,20rem)] [@media(orientation:landscape)_and_(max-height:560px)]:max-w-none [@media(min-height:700px)]:max-h-[46vh]"
          >
            <div className="flex items-baseline justify-between gap-3">
              <h1 className="font-display text-lg leading-tight text-accent">Capt. Valerie</h1>
              <p className="text-sm text-muted">
                {hpShown}/{maxShown}
              </p>
            </div>
            <div
              className="mt-2 h-2 overflow-hidden rounded-full bg-line"
              role="progressbar"
              aria-label="Valerie health"
              aria-valuemin={0}
              aria-valuemax={maxShown}
              aria-valuenow={hpShown}
            >
              <div
                className={hud.low ? "h-full bg-danger" : "h-full bg-ok"}
                style={{ width: `${(hpShown / maxShown) * 100}%` }}
              />
            </div>
            <p className="mt-2 text-sm text-fg">
              Sgt. Maya <strong className="text-accent">{mayaShown}</strong>
              <span className="text-muted">/{mayaMaxShown}</span>
              {mayaShown <= 0 && <span className="text-danger"> · down</span>}
            </p>
            <p className="mt-1 text-sm text-fg">
              Cpl. Bianca <strong className="text-accent">{biancaShown}</strong>
              <span className="text-muted">/{biancaMaxShown}</span>
              {biancaShown <= 0 && <span className="text-danger"> · down</span>}
            </p>
            <p className="mt-1 text-sm text-fg">
              Pvt. Luna <strong className="text-accent">{lunaShown}</strong>
              <span className="text-muted">/{lunaMaxShown}</span>
              {lunaShown <= 0 && <span className="text-danger"> · down</span>}
            </p>
            <p className="mt-2 text-sm text-fg">
              Loyalty <strong className="text-accent">{loyaltyShown}</strong>
              {hud.partner && <span className="text-ok"> · cover partner</span>}
              {hud.worn && <span className="text-danger"> · plates buckled</span>}
            </p>
            <p className="hidden text-sm text-muted sm:block">
              {hud.mode === "hub"
                ? "Valerie, Sgt. Maya, Cpl. Bianca, and Pvt. Luna. Rifles ready."
                : hud.pendingAmbush
                  ? "Pick a tile for the ambush."
                  : "Green moves. Red shoots. Drag to orbit."}
              {hud.mode === "tactics" && hud.cursor && (
                <> Cursor tile {hud.cursor.x},{hud.cursor.y}.</>
              )}
            </p>
            <p className="mt-1 text-sm font-medium text-fg">
              {hud.turn}
            </p>
            {hud.mode === "hub" ? (
              <div className="mt-3 flex flex-wrap gap-2">
                <HudButton disabled={!hud.canHub} aria-label="Talk with the squad" onClick={() => gameRef.current?.talk()}>
                  <MessageSquare className="size-4" aria-hidden />
                  Talk
                </HudButton>
                <HudButton tone="accent" disabled={!hud.canHub} aria-label={hud.campKitTarget === "intact" ? `Field kit on ${hud.campKitCount} of 4. Press to swap back to camp clothes.` : `Field kit on ${hud.campKitCount} of 4, camp clothes on ${4 - hud.campKitCount} of 4. Press to put the field kit on.`} aria-pressed={hud.campKitCount === 4 ? true : hud.campKitCount > 0 ? "mixed" : false} onClick={() => gameRef.current?.swapKit()}>
                  Field kit
                </HudButton>
                <HudButton tone="accent" disabled={!hud.canHub} aria-label="Deploy to Forest Ridge" onClick={() => gameRef.current?.deploy()}>
                  <Shield className="size-4" aria-hidden />
                  Deploy
                </HudButton>
                {hud.deploying && (
                  <HudButton aria-label="Cancel deploy and stay in camp" onClick={() => gameRef.current?.cancelDeploy()}>
                    Cancel deploy
                  </HudButton>
                )}
              </div>
            ) : (
              <div className="mt-3 flex flex-wrap gap-2">
                <HudButton
                  aria-label="Cover ambush"
                  disabled={!hud.canAct}
                  aria-pressed={hud.pendingAmbush}
                  onClick={() => gameRef.current?.ambushAction()}
                >
                  <Crosshair className="size-4" aria-hidden />
                  Cover ambush
                </HudButton>
                <HudButton disabled={!hud.canWait} aria-label="Hold position" onClick={() => gameRef.current?.hold()}>
                  <Hourglass className="size-4" aria-hidden />
                  Hold
                </HudButton>
                <HudButton
                  disabled={!hud.canReset}
                  aria-label="Reset the ridge"
                  aria-pressed={hud.resetQueued}
                  onClick={() => gameRef.current?.reset()}
                >
                  <RotateCcw className="size-4" aria-hidden />
                  Reset
                </HudButton>
                <HudButton
                  disabled={!hud.canCamp}
                  aria-label="Return to camp"
                  aria-pressed={hud.campQueued}
                  onClick={() => gameRef.current?.camp()}
                >
                  <Tent className="size-4" aria-hidden />
                  Camp
                </HudButton>
              </div>
            )}
            <p className="mt-2 text-xs text-muted">
              <span className="hidden [@media(pointer:coarse)]:inline">Touch: tap a green tile to move, a red tile to fire · drag to orbit · pinch to zoom · tap the buttons to talk, swap kit, deploy, ambush, hold, reset, camp, or pause</span>
              <span className="[@media(pointer:coarse)]:hidden">{hud.mode === "hub" ? "Keys in camp: T talk · K kit · G deploy · Esc pause" : "Keys in battle: arrows/WASD tile · Enter confirm · B ambush · H hold · C camp · R reset · Esc pause"}</span>
            </p>
            {hud.log.length > 0 && (
              <div
                className="mt-2 max-h-16 space-y-1 overflow-auto text-xs text-muted sm:max-h-24 sm:text-sm"
                role="group"
                aria-label="Battle log, newest first" tabIndex={0}
              >
                {hud.log.map((line, i) => (
                  <p key={i}>{line}</p>
                ))}
              </div>
            )}
          </section>
        )}
      </div>
      {pctShown !== null && (
        <p aria-hidden="true" className="pointer-events-none absolute top-[28%] left-1/2 z-20 -translate-x-1/2 font-display text-5xl text-accent">
          {pctShown}%
        </p>
      )}
      {hud.paused && hud.ended === "none" && (
        <div ref={overlayRef} className="absolute inset-0 z-30 flex items-center justify-center bg-bg/75 p-4" data-hud>
          <section role="dialog" aria-modal="true" aria-label="Paused" className="max-h-[calc(100dvh-2rem)] w-[min(24rem,calc(100vw-2rem))] overflow-auto rounded-xl border border-line bg-surface p-5">
            <p className="text-xs tracking-wide text-accent uppercase">Paused</p>
            <h2 className="mt-1 font-display text-3xl leading-tight text-fg">Hold fire</h2>
            <p className="mt-3 text-sm text-muted">The ridge waits. Resume, or leave the line.</p>
            <div className="mt-4 flex flex-col gap-2">
              <HudButton tone="accent" onClick={() => gameRef.current?.togglePause()}>
                <Play className="size-4" aria-hidden />
                Resume
              </HudButton>
              {hud.mode === "tactics" && (
                <>
                  <HudButton onClick={() => gameRef.current?.camp()}>
                    <Tent className="size-4" aria-hidden />
                    Return to camp
                  </HudButton>
                  <HudButton onClick={() => gameRef.current?.reset()}>
                    <RotateCcw className="size-4" aria-hidden />
                    Reset the ridge
                  </HudButton>
                </>
              )}
            </div>
          </section>
        </div>
      )}
      {hud.ended === "down" && (
        <div ref={overlayRef} className="absolute inset-0 z-30 flex items-end justify-center bg-bg/55 p-4 sm:items-center" data-hud>
          <section role="dialog" aria-modal="true" aria-label="Game over — Valerie is down" className="w-full max-w-sm rounded-xl border border-line bg-surface p-5">
            <p className="text-xs tracking-wide text-danger uppercase">Game over</p>
            <h2 className="mt-1 font-display text-3xl leading-tight text-fg">Valerie is down</h2>
            <p className="mt-3 text-sm text-muted">She dropped flat in the dirt. The kit did not hold.</p>
            <div className="mt-4 flex flex-col gap-2">
              <HudButton tone="accent" onClick={() => gameRef.current?.camp()}>
                <Tent className="size-4" aria-hidden />
                Return to camp
              </HudButton>
              <HudButton onClick={() => gameRef.current?.reset()}>
                <RotateCcw className="size-4" aria-hidden />
                Try the ridge again
              </HudButton>
            </div>
          </section>
        </div>
      )}
      {hud.ended === "clear" && (
        <div ref={overlayRef} className="absolute inset-0 z-30 flex items-end justify-center bg-bg/55 p-4 sm:items-center" data-hud>
          <section role="dialog" aria-modal="true" aria-label="Ridge clear" className="w-full max-w-sm rounded-xl border border-line bg-surface p-5">
            <p className="text-xs tracking-wide text-ok uppercase">Ridge clear</p>
            <h2 className="mt-1 font-display text-3xl leading-tight text-fg">The timber is quiet</h2>
            <p className="mt-3 text-sm text-muted">
              Both hostiles are down. Loyalty is {loyaltyShown}
              {hud.partner ? ", and cover partner stays with her." : "."}
            </p>
            <div className="mt-4 flex flex-col gap-2">
              <HudButton tone="accent" onClick={() => gameRef.current?.camp()}>
                <Tent className="size-4" aria-hidden />
                Return to camp
              </HudButton>
              <HudButton onClick={() => gameRef.current?.reset()}>
                <RotateCcw className="size-4" aria-hidden />
                Run the ridge again
              </HudButton>
            </div>
          </section>
        </div>
      )}
    </main>
    </>
  );
}

function HudButton({
  tone = "ghost",
  className = "",
  children,
  onClick,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { tone?: "ghost" | "accent" }) {
  const pressed = rest["aria-pressed"];
  const look =
    tone === "accent"
      ? "border-accent bg-accent text-bg hover:opacity-90"
      : "border-line bg-bg/70 text-fg hover:border-accent hover:text-accent";
  // Round 17 pressed styling: stable labels carry state in
  // aria-pressed only, so sighted players need the pressed look too.
  const pressedLook =
    pressed === true
      ? " shadow-[inset_0_0_0_2px_currentColor] brightness-125 underline underline-offset-4"
      : pressed === "mixed"
        ? " shadow-[inset_0_0_0_2px_currentColor] brightness-110"
        : "";
  const tap = useTapGate((e) => {
    onClick?.(e);
    // A pointer click must not leave focus on the HUD button, or the
    // next Enter re-triggers it instead of confirming the tile.
    // Keyboard activation (detail 0) keeps focus where the player put it.
    if (e.detail > 0) {
      const canvas = document.querySelector("canvas");
      const main = document.querySelector("main");
      // Round 17b: canvas.inert is false when <main> carries inert;
      // focusing inside an inert main drops focus to <body>.
      if (canvas && !canvas.inert && !main?.inert) {
        e.currentTarget.blur();
        canvas.focus({ preventScroll: true });
      }
    }
  });
  return (
    <button
      {...rest}
      {...tap}
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-40 ${look}${pressedLook} ${className}`}
    >
      {children}
    </button>
  );
}

// Round 16 (Gabriel better routes): one pointer-event tap rule for every
// button, matching the canvas tiles — mouse/touch/pen unified through
// Pointer Events (no touch+mouse double-fire: activation still happens
// once, on click; the pointer handlers only gate it), right/middle
// buttons ignored, a press held over 800 ms is not a tap, sliding off
// the button or a context menu / pointercancel clears the pending tap.
// Keyboard and screen-reader activation (click with detail 0, no
// preceding pointer press) always passes.
function useTapGate(onClick?: MouseEventHandler<HTMLButtonElement>) {
  const down = useRef<{ id: number; at: number } | null>(null);
  const suppressAt = useRef(0);
  const suppress = () => {
    suppressAt.current = performance.now();
  };
  return {
    onPointerDown: (e: React.PointerEvent<HTMLButtonElement>) => {
      suppressAt.current = 0;
      if (e.button !== 0 && e.pointerType !== "touch") {
        suppress();
        down.current = null;
        return;
      }
      down.current = { id: e.pointerId, at: performance.now() };
      try {
        e.currentTarget.setPointerCapture(e.pointerId);
      } catch {
        // Capture is best-effort; window-level click still gates.
      }
    },
    onPointerUp: (e: React.PointerEvent<HTMLButtonElement>) => {
      if (!down.current || e.pointerId !== down.current.id) return;
      const held = performance.now() - down.current.at;
      const r = e.currentTarget.getBoundingClientRect();
      const outside =
        e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      down.current = null;
      if (held > 800 || outside || (e.button !== 0 && e.pointerType !== "touch")) suppress();
    },
    onPointerCancel: (e: React.PointerEvent<HTMLButtonElement>) => {
      if (down.current && e.pointerId === down.current.id) {
        down.current = null;
        suppress();
      }
    },
    onContextMenu: (e: React.MouseEvent<HTMLButtonElement>) => {
      e.preventDefault();
      down.current = null;
      suppress();
    },
    onKeyDown: (e: React.KeyboardEvent<HTMLButtonElement>) => {
      if (e.key === "Enter" || e.key === " ") {
        suppressAt.current = 0;
        down.current = null;
      }
    },
    onClick: (e: React.MouseEvent<HTMLButtonElement>) => {
      // Round 17b: keyboard/SR activation (detail 0) always passes —
      // a cancelled pointer press must not swallow an SR click that
      // lands inside the 1 s suppress window.
      if (e.detail > 0 && suppressAt.current && performance.now() - suppressAt.current < 1000) {
        suppressAt.current = 0;
        e.preventDefault();
        return;
      }
      if (e.detail > 0 && e.button !== 0) return;
      onClick?.(e);
    },
  };
}
