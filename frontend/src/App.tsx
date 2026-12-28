import React, { useEffect, useState } from "react";
import { SpeedInsights } from "@vercel/speed-insights/react";
import { AnalysisStudio } from "./components/AnalysisStudio";
import { ArchitectureStrip } from "./components/ArchitectureStrip";
import { Footer } from "./components/Footer";
import { HeroSection } from "./components/HeroSection";
import { Navbar } from "./components/Navbar";
import { ResearcherSection } from "./components/ResearcherSection";
import { SDFTBenchmarkLab } from "./components/SDFTBenchmarkLab";

type Theme = "dark" | "light";

export function App() {
  const [theme, setTheme] = useState<Theme>(() => {
    if (typeof window === "undefined") return "dark";
    const saved = window.localStorage.getItem("biosignal-theme");
    return saved === "light" ? "light" : "dark";
  });

  useEffect(() => {
    const root = document.documentElement;
    root.classList.remove("dark", "light");
    root.classList.add(theme);
    window.localStorage.setItem("biosignal-theme", theme);
  }, [theme]);

  const toggleTheme = () => setTheme((t) => (t === "dark" ? "light" : "dark"));

  return (
    <div className="min-h-screen bg-obsidian-950 text-ivory transition-colors duration-200">
      <Navbar theme={theme} onToggleTheme={toggleTheme} />
      <main>
        <HeroSection theme={theme} />
        <ArchitectureStrip />
        <AnalysisStudio />
        <SDFTBenchmarkLab />
        <ResearcherSection />
      </main>
      <Footer />
      <SpeedInsights />
    </div>
  );
}

export default App;
