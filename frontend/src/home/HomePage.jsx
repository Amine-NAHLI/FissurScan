import { useEffect, useRef, useState } from "react";
import { drawInspection, drawLoadBars } from "./drawInspection.js";
import OuvrageArt from "./OuvrageArt.jsx";
import "./home.css";

const OUVRAGES = [
  {
    title: ["Tablier", "Nord"],
    id: "T-04",
    text: "Tablier de pont fictif, lecture par tuiles. Une fissure transversale est signalée, sans mesure certifiée de largeur.",
  },
  {
    title: ["Mur", "de quai"],
    id: "M-12",
    text: "Parement vertical avec joints. Le modèle distingue fissure et joint, et lève un doute si la photo est ambiguë.",
  },
  {
    title: ["Chaussée", "D2"],
    id: "C-07",
    text: "Surface de chaussée fissurée. Top-3 des classes, carte Grad-CAM, puis transfert à l'ingénieur si le cas est critique.",
  },
  {
    title: ["Culée", "Est"],
    id: "A-03",
    text: "Appui d'ouvrage. L'historique fictif complète la photo : évolution déclarée, priorité expliquée, planning proposé.",
  },
];

const STAGES = [
  {
    badge: "01",
    label: "Photo / Contrôle",
    title: ["La photo d'abord,", "le diagnostic ensuite."],
    text: "JPG ou PNG, 10 Mo maximum. Format, netteté et sujet sont vérifiés avant toute classification.",
    items: ["Contrôle fichier", "Aperçu tuilé", "Refus si hors sujet"],
    cap: ["FissurScan", "Contrôle photo"],
  },
  {
    badge: "02",
    label: "Vision / Grad-CAM",
    title: ["Six classes,", "une carte lisible."],
    text: "Tablier, mur ou chaussée, fissuré ou non. Top-3, tuiles signalées et Grad-CAM pour montrer où le modèle a regardé.",
    items: ["Top-3", "Grad-CAM", "Signal de doute"],
    cap: ["FissurScan", "Lecture Vision"],
  },
  {
    badge: "03",
    label: "Sources / Priorité",
    title: ["Le contexte vient", "des documents."],
    text: "Les réponses RAG citent document, date et page. La priorité est un score expliqué, jamais un verdict de sécurité.",
    items: ["RAG sourcé", "Score expliqué", "Planning proposé"],
    cap: ["FissurScan", "Aide à décider"],
  },
  {
    badge: "04",
    label: "Ingénieur / Rapport",
    title: ["L'ingénieur tranche,", "le PDF trace."],
    text: "Correction, validation et export. FissurScan conserve le journal et ne déclare jamais un ouvrage sûr.",
    items: ["Validation", "Journal", "Export PDF"],
    cap: ["FissurScan", "Main de l'ingénieur"],
  },
];

function clamp(v, a = 0, b = 1) {
  return Math.max(a, Math.min(b, v));
}

function isSmall() {
  return window.innerWidth <= 820 || window.innerHeight > window.innerWidth;
}

function SplitLine({ text, className }) {
  return (
    <span className={className}>
      {[...text].map((ch, i) => (
        <span className="ch" key={`${text}-${i}`}>
          {ch}
        </span>
      ))}
    </span>
  );
}

function MaskedHeading({ lines, className }) {
  return (
    <h2 className={className}>
      {lines.map((line, i) => (
        <span className="ln" key={i}>
          <span>{line}</span>
        </span>
      ))}
    </h2>
  );
}

export default function HomePage() {
  const heroRef = useRef(null);
  const heroCanvasRef = useRef(null);
  const cellsRef = useRef(null);
  const copyARef = useRef(null);
  const copyBRef = useRef(null);
  const galleryRef = useRef(null);
  const processRef = useRef(null);
  const bandRef = useRef(null);
  const timersRef = useRef([]);
  const introDoneRef = useRef(false);
  const copyAOnRef = useRef(false);
  const copyBOnRef = useRef(false);
  const stageRef = useRef(0);
  const [stage, setStage] = useState(0);
  const [wipeKey, setWipeKey] = useState(0);
  const [loginNote, setLoginNote] = useState("");

  const clearTimers = () => {
    timersRef.current.forEach((id) => window.clearTimeout(id));
    timersRef.current = [];
  };

  const charsIn = (block, on) => {
    if (!block) return;
    clearTimers();
    const lines = block.querySelectorAll("h1 .l1, h1 .l2");
    const fades = block.querySelectorAll(".fadeup");
    if (!on) {
      block.querySelectorAll(".ch, .fadeup").forEach((el) => el.classList.remove("in"));
      return;
    }
    lines.forEach((line, li) => {
      line.querySelectorAll(".ch").forEach((ch, i) => {
        const id = window.setTimeout(() => ch.classList.add("in"), li * 30 + i * 8);
        timersRef.current.push(id);
      });
    });
    fades.forEach((el, k) => {
      const id = window.setTimeout(() => el.classList.add("in"), 120 + k * 120);
      timersRef.current.push(id);
    });
  };

  useEffect(() => {
    history.scrollRestoration = "manual";
    window.scrollTo(0, 0);
    const onUnload = () => window.scrollTo(0, 0);
    window.addEventListener("beforeunload", onUnload);

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const cells = cellsRef.current;
    const small = isSmall();
    const gc = small ? 5 : 10;
    const stag = small ? 90 : 52;
    const bar = 280;
    const dur = (gc - 1) * stag + bar;

    const sizeCells = () => {
      if (!cells) return;
      cells.width = window.innerWidth;
      cells.height = window.innerHeight;
    };
    sizeCells();

    if (reduced) {
      introDoneRef.current = true;
      if (cells) cells.style.display = "none";
      charsIn(copyARef.current, true);
      copyAOnRef.current = true;
    } else if (cells) {
      drawLoadBars(cells, 0, gc, stag, bar, "#efe8de");
      const startReveal = () => {
        const t0 = performance.now() + 150;
        const tick = (now) => {
          const ms = now - t0;
          if (ms < 0) {
            requestAnimationFrame(tick);
            return;
          }
          drawLoadBars(cells, ms, gc, stag, bar, "#efe8de");
          if (ms < dur) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
        window.setTimeout(() => {
          introDoneRef.current = true;
        }, 150 + dur - 250);
        window.setTimeout(() => {
          cells.style.display = "none";
        }, 150 + dur + 100);
      };
      const failsafe = window.setTimeout(startReveal, 400);
      window.setTimeout(() => window.clearTimeout(failsafe), 2500);
    }

    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("in");
          io.unobserve(entry.target);
        });
      },
      { threshold: 0.25 }
    );
    document.querySelectorAll(".rv, .proof .fadeup, .process .fadeup, .stage .fadeup, .band .fadeup").forEach((el) => {
      io.observe(el);
    });

    let raf = 0;
    const loop = () => {
      try {
        heroFrame();
      } catch {
        /* keep the loop alive */
      }
      try {
        galleryFrame();
      } catch {
        /* keep the loop alive */
      }
      try {
        processFrame();
      } catch {
        /* keep the loop alive */
      }
      try {
        bandFrame();
      } catch {
        /* keep the loop alive */
      }
      raf = requestAnimationFrame(loop);
    };

    const heroFrame = () => {
      const hero = heroRef.current;
      const canvas = heroCanvasRef.current;
      if (!hero || !canvas) return;
      const rect = hero.getBoundingClientRect();
      if (rect.bottom < 0 || rect.top > window.innerHeight) return;
      const raw = clamp(-rect.top / (hero.offsetHeight - window.innerHeight));
      const heroP = clamp(raw / 0.82);
      drawInspection(canvas, heroP);

      const scrim = hero.querySelector(".scrimL");
      if (scrim) scrim.style.opacity = String(1 - clamp((heroP - 0.18) / 0.28));

      const copyA = copyARef.current;
      const copyB = copyBRef.current;
      if (copyA) {
        const a = 1 - clamp((heroP - 0.47) / 0.09);
        copyA.style.opacity = String(a);
        copyA.style.filter = `blur(${(1 - a) * 6}px)`;
        if (introDoneRef.current && heroP < 0.44 && !copyAOnRef.current) {
          charsIn(copyA, true);
          copyAOnRef.current = true;
        }
        if (heroP > 0.56 && copyAOnRef.current) {
          charsIn(copyA, false);
          copyAOnRef.current = false;
        }
      }
      if (copyB) {
        if (heroP > 0.58 && !copyBOnRef.current) {
          copyB.classList.add("on");
          charsIn(copyB, true);
          copyBOnRef.current = true;
        } else if (heroP <= 0.58 && copyBOnRef.current) {
          copyB.classList.remove("on");
          charsIn(copyB, false);
          copyBOnRef.current = false;
        }
      }
    };

    const galleryFrame = () => {
      const section = galleryRef.current;
      if (!section) return;
      const rect = section.getBoundingClientRect();
      const smallScreen = isSmall();
      const pitch = smallScreen ? window.innerWidth : window.innerWidth * 0.8;
      const travel = pitch * 3;
      section.style.height = `${window.innerHeight + travel * (smallScreen ? 1.1 : 1)}px`;
      if (rect.bottom < 0 || rect.top > window.innerHeight) return;
      const p = clamp(-rect.top / (section.offsetHeight - window.innerHeight));
      const x = -p * travel;
      const slides = section.querySelectorAll(".slide");
      slides.forEach((slide, i) => {
        const slideX = i * pitch + x;
        slide.style.transform = `translate3d(${slideX}px,0,0)`;
        const card = slide.querySelector(".card");
        const txt = slide.querySelector(".txt");
        if (txt) txt.style.opacity = String(clamp(1 - Math.abs(slideX / pitch) * 1.1, 0.12, 1));
        if (!card) return;
        if (smallScreen) {
          card.style.transform = "none";
          return;
        }
        const cardRect = card.getBoundingClientRect();
        const cl = cardRect.left + cardRect.width / 2;
        const rest = window.innerWidth * 0.63;
        const d = (cl - rest) / window.innerWidth;
        const rot = clamp(d < 0 ? d * 120 : d * 70, -62, 32);
        card.style.transformOrigin = d < 0 ? "100% 50%" : "0% 50%";
        card.style.transform = `translateY(-50%) perspective(${window.innerWidth * 0.9}px) rotateY(${rot}deg)`;
      });
      const fill = section.querySelector(".prog i");
      if (fill) fill.style.width = `${p * 100}%`;
    };

    const processFrame = () => {
      const section = processRef.current;
      if (!section) return;
      const rect = section.getBoundingClientRect();
      if (rect.bottom < 0 || rect.top > window.innerHeight) return;
      const stages = [...section.querySelectorAll(".stage")];
      const refY = isSmall() ? window.innerHeight * 0.7 : window.innerHeight * 0.5;
      let best = 0;
      let bestDist = Infinity;
      stages.forEach((el, i) => {
        const r = el.getBoundingClientRect();
        const dist = Math.abs(r.top + r.height / 2 - refY);
        if (dist < bestDist) {
          bestDist = dist;
          best = i;
        }
      });
      if (best !== stageRef.current) {
        stageRef.current = best;
        setStage(best);
        setWipeKey((k) => k + 1);
      }
    };

    const bandFrame = () => {
      const band = bandRef.current;
      if (!band) return;
      const rect = band.getBoundingClientRect();
      if (rect.bottom < 0 || rect.top > window.innerHeight) return;
      const img = band.querySelector(".img");
      const wash = band.querySelector(".wash");
      if (img) img.style.transform = `translate3d(0, ${rect.top * 0.08}px, 0)`;
      if (wash) {
        const o = 0.55 * (1 - clamp((window.innerHeight - rect.top) / (window.innerHeight * 0.75)));
        wash.style.opacity = String(o);
      }
    };

    const onResize = () => {
      sizeCells();
    };
    window.addEventListener("resize", onResize);
    raf = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      window.removeEventListener("beforeunload", onUnload);
      io.disconnect();
      clearTimers();
    };
  }, []);

  useEffect(() => {
    const wipe = processRef.current?.querySelector(".lay.wipe");
    if (!wipe) return undefined;
    const id = requestAnimationFrame(() => {
      requestAnimationFrame(() => wipe.classList.add("go"));
    });
    return () => cancelAnimationFrame(id);
  }, [wipeKey, stage]);

  const scrollToSlide = (dir) => {
    const section = galleryRef.current;
    if (!section) return;
    const smallScreen = isSmall();
    const pitch = smallScreen ? window.innerWidth : window.innerWidth * 0.8;
    const travel = pitch * 3;
    const height = window.innerHeight + travel * (smallScreen ? 1.1 : 1);
    const rect = section.getBoundingClientRect();
    const p = clamp(-rect.top / (height - window.innerHeight));
    const current = Math.round(p * 3);
    const next = clamp(current + dir, 0, 3);
    const top = window.scrollY + rect.top + (next / 3) * (height - window.innerHeight);
    window.scrollTo({ top, behavior: "smooth" });
  };

  return (
    <div className="home">
      <a className="skip" href="#proof">
        Aller au contenu
      </a>
      <nav className="nav" aria-label="Navigation principale">
        <span className="mark" aria-hidden="true">
          <svg viewBox="0 0 26 14" width="26" height="14" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
            <path d="M1 8c2.2-3.4 3.4.8 5.4-2.2 1.6 3.6 3.2 3.6 5.2 0s3.4-3.4 5.2 0 3.2 3.2 5.2 0" />
          </svg>
        </span>
        <a className="link" href="#process">
          Méthode
        </a>
        <a className="link" href="#proof">
          Preuves
        </a>
        <a className="link" href="#gallery">
          Ouvrages
        </a>
        <a className="link" href="#band">
          Prudence
        </a>
        <a className="quote" href="#connexion">
          Connexion
        </a>
      </nav>

      <section className="hero" id="hero" ref={heroRef}>
        <div className="stick">
          <div className="media">
            <canvas ref={heroCanvasRef} aria-label="Surface de béton inspectée, du croquis à la carte Grad-CAM" />
          </div>
          <div className="scrimL" />
          <div className="scrim" />
          <canvas className="cells" ref={cellsRef} />
          <div className="copy" ref={copyARef}>
            <p className="fadeup">
              Aide à l'inspection du béton. Classification, carte Grad-CAM et doute signalé — sans jamais déclarer un
              ouvrage sûr.
            </p>
            <h1>
              <SplitLine className="l1" text="Une photo de béton," />
              <SplitLine className="l2" text="lue tuile par tuile." />
            </h1>
          </div>
          <div className="copy b" ref={copyBRef}>
            <p className="fadeup">
              De la photo au rapport, FissurScan prépare l'avis. L'ingénieur corrige, valide, et reste responsable de la
              décision.
            </p>
            <h1>
              <SplitLine className="l1" text="— et un avis" />
              <SplitLine className="l2" text="qui reste prudent." />
            </h1>
            <div className="cta fadeup">
              <a className="btn" href="#connexion">
                Ouvrir l'espace
              </a>
              <a className="ghost" href="#gallery">
                Voir les ouvrages
              </a>
            </div>
          </div>
        </div>
      </section>

      <section className="proof" id="proof">
        <div className="top">
          <MaskedHeading
            className="rv"
            lines={[
              "Classé, expliqué,",
              <>
                et jamais déclaré <span className="acc">sûr.</span>
              </>,
            ]}
          />
          <p className="lead fadeup">
            FissurScan aide à inspecter un tablier, un mur ou une chaussée. Chaque chiffre décrit l'outil, pas un
            diagnostic d'ouvrage réel.
          </p>
        </div>
        <div className="stats">
          {[
            ["6", "Classes Vision"],
            ["Top-3", "Par photo et tuile"],
            ["Grad-CAM", "Carte d'attention"],
            ["0", "Verdict de sécurité"],
          ].map(([value, label], k) => (
            <div className="fadeup" key={label} style={{ transitionDelay: `${k * 0.08 + 0.15}s` }}>
              <b>{value}</b>
              <span>{label}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="gallery" id="gallery" ref={galleryRef}>
        <div className="stick">
          <div className="track">
            {OUVRAGES.map((item, i) => (
              <article className="slide" key={item.id}>
                <div className="txt">
                  <div className="eyebrow">Ouvrage 0{i + 1} / 04</div>
                  <h3>
                    {item.title[0]}
                    <br />
                    {item.title[1]}
                  </h3>
                  <hr />
                  <div className="eyebrow">Identifiant fictif</div>
                  <div className="val">{item.id}</div>
                  <p>{item.text}</p>
                  <a className="more eyebrow" href="#process">
                    Voir la méthode →
                  </a>
                </div>
                <div className="card">
                  <OuvrageArt index={i} label={item.id} />
                </div>
              </article>
            ))}
          </div>
          <button className="arrow prev" type="button" aria-label="Ouvrage précédent" onClick={() => scrollToSlide(-1)}>
            <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.6">
              <path d="M12.5 4 6.5 10l6 6" />
            </svg>
          </button>
          <button className="arrow next" type="button" aria-label="Ouvrage suivant" onClick={() => scrollToSlide(1)}>
            <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.6">
              <path d="M7.5 4l6 6-6 6" />
            </svg>
          </button>
          <div className="prog">
            <i />
          </div>
        </div>
      </section>

      <section className="process" id="process" ref={processRef}>
        <div className="intro">
          <MaskedHeading
            className="rv"
            lines={[
              "Une photo devient un avis,",
              <>
                une étape <span className="acc">à la fois.</span>
              </>,
            ]}
          />
          <p className="lead fadeup">
            Contrôle, Vision, sources et validation restent dans le même parcours. L'agent prépare ; l'ingénieur décide.
          </p>
        </div>
        <div className="proc">
          <div>
            {STAGES.map((item) => (
              <article className="stage" key={item.badge}>
                <div className="badge-row fadeup">
                  <b>{item.badge}</b>
                  <span className="eyebrow">{item.label}</span>
                </div>
                <h3 className="rv">
                  {item.title.map((line) => (
                    <span className="ln" key={line}>
                      <span>{line}</span>
                    </span>
                  ))}
                </h3>
                <p className="fadeup">{item.text}</p>
                <ul className="fadeup">
                  {item.items.map((entry) => (
                    <li key={entry}>{entry}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
          <div className="pcol">
            <div className="pcard">
              <div className="lay">
                <OuvrageArt index={0} label="ÉTAPE 01" />
              </div>
              {stage > 0 ? (
                <div className="lay wipe" key={wipeKey}>
                  <OuvrageArt index={stage} label={`ÉTAPE 0${stage + 1}`} />
                </div>
              ) : null}
              <div className="cap">
                {STAGES[stage].cap[0]}
                <br />
                {STAGES[stage].cap[1]}
              </div>
            </div>
          </div>
        </div>
      </section>

      <div className="strip" />

      <section className="band" id="band" ref={bandRef}>
        <div className="img">
          <OuvrageArt index={2} label="" />
        </div>
        <div className="shade" />
        <div className="wash" />
        <MaskedHeading className="rv" lines={["FissurScan", "Aide à décider"]} />
        <div className="st fadeup">
          <b>Ingénieur</b>
          <span>Validation requise</span>
        </div>
      </section>

      <section className="access" id="connexion">
        <h2>Entrer dans l'espace d'inspection</h2>
        <p className="note">
          Deux rôles sont prévus : l'inspecteur dépose photos et notes ; l'ingénieur corrige, valide et exporte. La
          connexion réelle arrive avec le Build 1.
        </p>
        <div className="roles">
          <article>
            <h3>Inspecteur</h3>
            <p>Charge une photo, lit le Top-3 et le doute, pose une question sourcée.</p>
          </article>
          <article>
            <h3>Ingénieur</h3>
            <p>Relit l'avis, corrige, valide, et exporte le rapport PDF.</p>
          </article>
        </div>
        <form
          className="note"
          style={{ marginTop: 24 }}
          onSubmit={(event) => {
            event.preventDefault();
            setLoginNote("La connexion sera branchée au Build 1. Cette page présente seulement l'accueil.");
          }}
        >
          <button className="cta btn" type="submit" style={{ background: "var(--lt)", color: "var(--ink)", border: 0, borderRadius: 999, padding: "12px 22px" }}>
            Continuer
          </button>
          {loginNote ? <p style={{ marginTop: 12 }}>{loginNote}</p> : null}
        </form>
        <p className="caution">
          FissurScan est un outil d'aide à la décision. Il ne déclare jamais un ouvrage sûr, ne mesure pas une largeur
          certifiée, et transfère tout cas critique à un ingénieur.
        </p>
      </section>
    </div>
  );
}
