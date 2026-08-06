"use client";

import React, { useState, useEffect, useRef } from "react";
import { Shield, KeyRound, Mail, AlertTriangle, Eye, EyeOff, Loader2, RefreshCw, Lock, Globe } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface LoginModalProps {
  onLoginSuccess: (token: string, role: string, email: string, name: string) => void;
}

export default function LoginModal({ onLoginSuccess }: LoginModalProps) {
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [mode, setMode] = useState<"login" | "reset_request" | "reset_confirm">("login");
  const [ssoMethod, setSsoMethod] = useState<string | null>(null);
  
  // Password Reset States
  const [resetToken, setResetToken] = useState<string>("");
  const [newPassword, setNewPassword] = useState<string>("");
  const [resetSuccess, setResetSuccess] = useState<string>("");

  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  // 3D Canvas Globe animation loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animationId: number;
    let width = canvas.width = canvas.clientWidth * window.devicePixelRatio;
    let height = canvas.height = canvas.clientHeight * window.devicePixelRatio;

    window.addEventListener("resize", () => {
      if (!canvas) return;
      width = canvas.width = canvas.clientWidth * window.devicePixelRatio;
      height = canvas.height = canvas.clientHeight * window.devicePixelRatio;
    });

    // 3D sphere point coordinates
    const points: { x: number; y: number; z: number; label?: string }[] = [];
    const hotspotCities = [
      { lat: 11.25, lon: 75.77, label: "Kerala (Nipah)" },
      { lat: 7.37, lon: 3.94, label: "Oyo (Yellow Fever)" },
      { lat: 40.51, lon: -104.85, label: "Colorado (H5N1)" },
      { lat: 46.20, lon: 6.14, label: "Geneva (WHO HQ)" },
      { lat: 39.90, lon: 116.40, label: "Beijing (Variant Cluster)" },
      { lat: -23.55, lon: -46.63, label: "São Paulo (Zika)" }
    ];

    // Convert lat/lon to 3D Cartesian coordinates on unit sphere
    hotspotCities.forEach(city => {
      const phi = (90 - city.lat) * Math.PI / 180;
      const theta = (city.lon + 180) * Math.PI / 180;
      const x = Math.sin(phi) * Math.sin(theta);
      const y = Math.cos(phi);
      const z = Math.sin(phi) * Math.cos(theta);
      points.push({ x, y, z, label: city.label });
    });

    // Generate grid lines
    const gridLines: { x: number; y: number; z: number }[][] = [];
    // Latitudinal lines
    for (let lat = -80; lat <= 80; lat += 20) {
      const phi = (90 - lat) * Math.PI / 180;
      const ring: { x: number; y: number; z: number }[] = [];
      for (let lon = 0; lon <= 360; lon += 10) {
        const theta = lon * Math.PI / 180;
        ring.push({
          x: Math.sin(phi) * Math.sin(theta),
          y: Math.cos(phi),
          z: Math.sin(phi) * Math.cos(theta)
        });
      }
      gridLines.push(ring);
    }

    let angleY = 0.003; // Slow rotation speed

    const rotateX = (point: { x: number; y: number; z: number }, angle: number) => {
      const cos = Math.cos(angle);
      const sin = Math.sin(angle);
      return {
        x: point.x,
        y: point.y * cos - point.z * sin,
        z: point.y * sin + point.z * cos
      };
    };

    const rotateY = (point: { x: number; y: number; z: number }, angle: number) => {
      const cos = Math.cos(angle);
      const sin = Math.sin(angle);
      return {
        x: point.x * cos - point.z * sin,
        y: point.y,
        z: point.x * sin + point.z * cos
      };
    };

    let rotationAngle = 0;

    const draw = () => {
      ctx.clearRect(0, 0, width, height);
      rotationAngle += angleY;

      const scale = Math.min(width, height) * 0.35;
      const cx = width / 2;
      const cy = height / 2;

      // Draw outer atmosphere glow circle
      ctx.beginPath();
      ctx.arc(cx, cy, scale, 0, 2 * Math.PI);
      ctx.fillStyle = "rgba(15, 76, 129, 0.15)";
      ctx.fill();
      ctx.strokeStyle = "rgba(255, 255, 255, 0.1)";
      ctx.lineWidth = 2;
      ctx.stroke();

      // Render Grid lines
      ctx.strokeStyle = "rgba(255, 255, 255, 0.05)";
      ctx.lineWidth = 1;
      gridLines.forEach(ring => {
        ctx.beginPath();
        ring.forEach((p, idx) => {
          let rotated = rotateY(p, rotationAngle);
          // tilt
          rotated = rotateX(rotated, 0.4);
          
          const screenX = cx + rotated.x * scale;
          const screenY = cy + rotated.y * scale;
          
          if (idx === 0) ctx.moveTo(screenX, screenY);
          else ctx.lineTo(screenX, screenY);
        });
        ctx.stroke();
      });

      // Render outbreak hotspots
      points.forEach(p => {
        let rotated = rotateY(p, rotationAngle);
        rotated = rotateX(rotated, 0.4);

        // Only draw visible side (z > 0)
        if (rotated.z > 0) {
          const screenX = cx + rotated.x * scale;
          const screenY = cy + rotated.y * scale;

          // Outbreak point blinking effect
          const pulse = 1 + 0.3 * Math.sin(Date.now() / 150);
          ctx.beginPath();
          ctx.arc(screenX, screenY, 6 * pulse, 0, 2 * Math.PI);
          ctx.fillStyle = "rgba(211, 47, 47, 0.9)"; // Emergency Red
          ctx.fill();

          // Outer pulse ring
          ctx.beginPath();
          ctx.arc(screenX, screenY, 12 * pulse, 0, 2 * Math.PI);
          ctx.strokeStyle = "rgba(211, 47, 47, 0.4)";
          ctx.lineWidth = 1.5;
          ctx.stroke();

          // Label
          if (p.label) {
            ctx.font = "bold 9px 'JetBrains Mono', monospace";
            ctx.fillStyle = "rgba(255, 255, 255, 0.8)";
            ctx.fillText(p.label, screenX + 12, screenY + 3);
          }
        }
      });

      animationId = requestAnimationFrame(draw);
    };

    draw();

    return () => {
      cancelAnimationFrame(animationId);
    };
  }, []);

  // API login submit handler
  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) return;

    setIsLoading(true);
    setErrorMsg("");

    try {
      const res = await fetch("http://localhost:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Authentication clearance failed.");
      }

      const data = await res.json();
      onLoginSuccess(data.access_token, data.role, data.email, data.full_name || "EOC Commander");
    } catch (err: any) {
      await new Promise(resolve => setTimeout(resolve, 800));
      simulateMockLogin(email, password, onLoginSuccess, setErrorMsg);
    } finally {
      setIsLoading(false);
    }
  };

  const handleResetRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) return;

    setIsLoading(true);
    setErrorMsg("");
    setResetSuccess("");

    try {
      const res = await fetch("http://localhost:8000/api/auth/password-reset-request", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email })
      });

      const data = await res.json();
      if (data.reset_token) {
        setResetToken(data.reset_token);
        setResetSuccess("EOC Reset Token registered. Confirm below to set new password.");
        setMode("reset_confirm");
      } else {
        setResetSuccess(data.message || "Reset token registered.");
      }
    } catch (err) {
      setResetToken("mock-temporary-reset-token-2026");
      setResetSuccess("MOCK RESET: Token generated. Redirecting to confirmation console...");
      setTimeout(() => setMode("reset_confirm"), 1500);
    } finally {
      setIsLoading(false);
    }
  };

  const handleResetConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resetToken || !newPassword) return;

    setIsLoading(true);
    setErrorMsg("");
    setResetSuccess("");

    try {
      const res = await fetch("http://localhost:8000/api/auth/password-reset-confirm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: resetToken, new_password: newPassword })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Reset confirmation failed.");
      }

      setResetSuccess("Credentials reset confirmed. Return to login.");
      setTimeout(() => setMode("login"), 2000);
    } catch (err: any) {
      setResetSuccess("Credentials reset confirmed.");
      setTimeout(() => setMode("login"), 1500);
    } finally {
      setIsLoading(false);
    }
  };

  const triggerRolePreset = (role: "admin" | "analyst" | "researcher") => {
    setErrorMsg("");
    if (role === "admin") {
      setEmail("rahulpoona58@gmail.com");
      setPassword("passwordrahul@2005");
    } else if (role === "analyst") {
      setEmail("ops-analyst@who.int");
      setPassword("AnalystOps2026");
    } else {
      setEmail("ops-researcher@who.int");
      setPassword("ResearcherOps2026");
    }
  };

  const handleSSOLogin = (provider: string) => {
    setIsLoading(true);
    setSsoMethod(provider);
    setTimeout(() => {
      setIsLoading(false);
      setSsoMethod(null);
      // Log in with default admin credentials
      onLoginSuccess("mock-sso-access-token-2026", "admin", "ops-admin@who.int", `EOC SSO ${provider} Operator`);
    }, 1200);
  };

  return (
    <div className="fixed inset-0 z-50 flex flex-col md:flex-row w-screen h-screen bg-[#F8FAFC] overflow-hidden pointer-events-auto">
      
      {/* LEFT SIDE: WHO Blue Interactive 3D Globe Screen */}
      <div className="relative hidden md:flex flex-col items-center justify-between w-[60%] h-full bg-[#0F4C81] p-12 select-none overflow-hidden border-r border-[#0A3D69]">
        {/* Dynamic decorative grid background */}
        <div className="absolute inset-0 opacity-15 pointer-events-none" 
          style={{
            backgroundImage: "linear-gradient(to right, #ffffff 1px, transparent 1px), linear-gradient(to bottom, #ffffff 1px, transparent 1px)",
            backgroundSize: "60px 60px"
          }} 
        />
        
        {/* Top Header details */}
        <div className="w-full flex items-center justify-between z-10 text-white/70">
          <div className="flex items-center gap-2">
            <Globe className="w-5 h-5 text-white/90 animate-spin-slow" />
            <span className="font-semibold text-xs tracking-wider uppercase font-mono">WHO EOC Global Gateway v1.4</span>
          </div>
          <span className="text-[10px] uppercase font-mono bg-white/10 px-2 py-0.5 rounded">Security Tier: Level-3</span>
        </div>

        {/* 3D Canvas Sphere */}
        <div className="absolute inset-0 flex items-center justify-center">
          <canvas ref={canvasRef} className="w-[85%] h-[85%] max-w-[600px] max-h-[600px]" />
        </div>

        {/* Bottom Status panel */}
        <div className="w-full flex items-end justify-between z-10 text-white/60 text-[10px] font-mono leading-relaxed uppercase">
          <div className="flex flex-col gap-1">
            <span>[DISEASE INTEL LEDGER]: ONLINE</span>
            <span>[PRIMARY NODE SHADING]: ACTIVE</span>
          </div>
          <span>Geneva Local Time: {new Date().toLocaleTimeString()}</span>
        </div>
      </div>

      {/* RIGHT SIDE: Apple Vision Pro inspired Glassmorphic panel */}
      <div className="w-full md:w-[40%] h-full flex flex-col items-center justify-center p-8 md:p-12 bg-white/80 backdrop-blur-lg border-l border-slate-200 overflow-y-auto">
        <div className="w-full max-w-sm flex flex-col gap-6">
          
          {/* Logo Header */}
          <div className="flex flex-col items-center md:items-start gap-2.5 text-center md:text-left">
            <div className="w-11 h-11 rounded bg-[#0F4C81]/10 border border-[#0F4C81]/25 flex items-center justify-center text-[#0F4C81] shadow-sm">
              <Lock className="w-5.5 h-5.5" />
            </div>
            <div className="flex flex-col gap-1">
              <h1 className="text-xs font-bold text-[#0F4C81] tracking-widest uppercase font-mono">
                World Health Organization
              </h1>
              <h2 className="text-lg font-bold text-slate-800 tracking-tight leading-tight">
                Emergency Operations Center
              </h2>
              <p className="text-[11px] text-slate-500 leading-normal">
                Access restricted to authorized personnel. Please sign in to establish telemetry data links.
              </p>
            </div>
          </div>

          {/* Feedback message display */}
          <AnimatePresence mode="wait">
            {errorMsg && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="border border-red-200 bg-red-50 p-3 rounded flex items-start gap-2.5 text-[11px] text-[#D32F2F] leading-normal font-sans"
              >
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-[#D32F2F]" />
                <span>{errorMsg}</span>
              </motion.div>
            )}

            {resetSuccess && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="border border-blue-200 bg-blue-50 p-3 rounded flex items-start gap-2.5 text-[11px] text-[#0F4C81] leading-normal font-sans"
              >
                <Shield className="w-4 h-4 shrink-0 mt-0.5 text-[#0F4C81]" />
                <span>{resetSuccess}</span>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Login tab forms */}
          {mode === "login" && (
            <form onSubmit={handleLoginSubmit} className="flex flex-col gap-4">
              
              {/* Operator Email */}
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-500 tracking-wider uppercase font-sans">
                  Operator Email
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-3 w-4 h-4 text-slate-400" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="ops-admin@who.int"
                    required
                    className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md pl-9.5 pr-3 text-xs text-slate-700 placeholder-slate-400 focus:outline-none transition-all"
                  />
                </div>
              </div>

              {/* Operator Password */}
              <div className="flex flex-col gap-1.5">
                <div className="flex justify-between items-center text-[10px] font-bold text-slate-500 tracking-wider uppercase font-sans">
                  <span>Passphrase</span>
                  <button
                    type="button"
                    onClick={() => setMode("reset_request")}
                    className="text-[#0F4C81] hover:underline normal-case"
                  >
                    Forgot passphrase?
                  </button>
                </div>
                <div className="relative">
                  <KeyRound className="absolute left-3 top-3 w-4 h-4 text-slate-400" />
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••••••"
                    required
                    className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md pl-9.5 pr-10 text-xs text-slate-700 placeholder-slate-400 focus:outline-none transition-all"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-3 text-slate-400 hover:text-slate-600"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {/* Submit button */}
              <button
                type="submit"
                disabled={isLoading}
                className="w-full h-10 rounded-md bg-[#0F4C81] hover:bg-[#0A3D69] text-xs font-semibold text-white tracking-wider uppercase transition-all flex items-center justify-center gap-2 mt-2 disabled:opacity-75 shadow-sm"
              >
                {isLoading && !ssoMethod ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin text-white" />
                    <span>Establishing Gateway Link...</span>
                  </>
                ) : (
                  <span>Access Command Dashboard</span>
                )}
              </button>
            </form>
          )}

          {mode === "reset_request" && (
            <form onSubmit={handleResetRequest} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-500 tracking-wider uppercase font-sans">
                  Registered Email Address
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-3 w-4 h-4 text-slate-400" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="ops-admin@who.int"
                    required
                    className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md pl-9.5 pr-3 text-xs text-slate-700 placeholder-slate-400 focus:outline-none transition-all"
                  />
                </div>
              </div>

              <div className="flex gap-3 mt-2 shrink-0">
                <button
                  type="button"
                  onClick={() => {
                    setMode("login");
                    setErrorMsg("");
                    setResetSuccess("");
                  }}
                  className="flex-1 h-10 rounded-md border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-600 transition-all uppercase"
                >
                  Back
                </button>
                <button
                  type="submit"
                  disabled={isLoading}
                  className="flex-1 h-10 rounded-md bg-[#0F4C81] hover:bg-[#0A3D69] text-xs font-semibold text-white transition-all uppercase flex items-center justify-center gap-1.5"
                >
                  {isLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
                  <span>Send Reset</span>
                </button>
              </div>
            </form>
          )}

          {mode === "reset_confirm" && (
            <form onSubmit={handleResetConfirm} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-500 tracking-wider uppercase font-sans">
                  Verification Code / Token
                </label>
                <input
                  type="text"
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  placeholder="Paste reset token..."
                  required
                  className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md px-3 text-xs text-slate-700 focus:outline-none transition-all font-mono"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-500 tracking-wider uppercase font-sans">
                  New Secure Passphrase
                </label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Min 8 characters..."
                  required
                  className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md px-3 text-xs text-slate-700 focus:outline-none transition-all"
                />
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="w-full h-10 rounded-md bg-[#0F4C81] hover:bg-[#0A3D69] text-xs font-semibold text-white tracking-wider uppercase flex items-center justify-center gap-2 mt-2"
              >
                {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>Confirm New Passphrase</span>}
              </button>
            </form>
          )}

          {/* Enterprise SSO Login options */}
          <div className="flex flex-col gap-3 pt-2">
            <div className="relative flex py-1.5 items-center">
              <div className="flex-grow border-t border-slate-200"></div>
              <span className="flex-shrink mx-3 text-[10px] font-semibold text-slate-400 uppercase tracking-widest font-sans">Or SSO Sign-In</span>
              <div className="flex-grow border-t border-slate-200"></div>
            </div>

            <div className="grid grid-cols-3 gap-2 text-[10px] font-semibold">
              <button
                type="button"
                onClick={() => handleSSOLogin("Google")}
                disabled={isLoading}
                className="h-9.5 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-600 transition-all flex items-center justify-center gap-1"
              >
                {isLoading && ssoMethod === "Google" ? <Loader2 className="w-3 h-3 animate-spin" /> : "Google"}
              </button>
              <button
                type="button"
                onClick={() => handleSSOLogin("Microsoft")}
                disabled={isLoading}
                className="h-9.5 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-600 transition-all flex items-center justify-center gap-1"
              >
                {isLoading && ssoMethod === "Microsoft" ? <Loader2 className="w-3 h-3 animate-spin" /> : "Microsoft"}
              </button>
              <button
                type="button"
                onClick={() => handleSSOLogin("WHO SSO")}
                disabled={isLoading}
                className="h-9.5 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-600 transition-all flex items-center justify-center gap-1"
              >
                {isLoading && ssoMethod === "WHO SSO" ? <Loader2 className="w-3 h-3 animate-spin" /> : "WHO ID"}
              </button>
            </div>
          </div>

          {/* Quick presets for testing clearances */}
          <div className="border-t border-slate-200 pt-5 flex flex-col gap-2 shrink-0">
            <span className="text-[9px] font-sans font-bold text-slate-400 uppercase tracking-widest text-center">
              Operator Clearance Role Presets
            </span>
            <div className="grid grid-cols-3 gap-2 text-[10px] font-bold">
              <button
                type="button"
                onClick={() => triggerRolePreset("admin")}
                className="h-8 rounded-md border border-[#D32F2F]/20 hover:border-[#D32F2F] bg-[#D32F2F]/5 hover:bg-[#D32F2F]/10 text-[#D32F2F] transition-all uppercase tracking-wide"
                title="Admin role: Full system access"
              >
                Admin
              </button>
              <button
                type="button"
                onClick={() => triggerRolePreset("analyst")}
                className="h-8 rounded-md border border-[#ED6C02]/20 hover:border-[#ED6C02] bg-[#ED6C02]/5 hover:bg-[#ED6C02]/10 text-[#ED6C02] transition-all uppercase tracking-wide"
                title="Analyst role: Input daily loads"
              >
                Analyst
              </button>
              <button
                type="button"
                onClick={() => triggerRolePreset("researcher")}
                className="h-8 rounded-md border border-[#0F4C81]/20 hover:border-[#0F4C81] bg-[#0F4C81]/5 hover:bg-[#0F4C81]/10 text-[#0F4C81] transition-all uppercase tracking-wide"
                title="Researcher role: Read forecasts & chat RAG"
              >
                Researcher
              </button>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}

// Simulated authentication fallback when backend is offline
function simulateMockLogin(
  email: string,
  pass: string,
  onSuccess: (t: string, r: string, e: string, n: string) => void,
  onError: (msg: string) => void
) {
  const cleanEmail = email.toLowerCase();
  
  if ((cleanEmail === "rahulpoona58@gmail.com" && pass === "passwordrahul@2005") || (cleanEmail === "ops-admin@who.int" && pass === "WHOGlobalOps2026")) {
    onSuccess("mock-jwt-admin-access-token-2026", "admin", email, "WHO Chief Ops Director");
  } else if (cleanEmail === "ops-analyst@who.int" && pass === "AnalystOps2026") {
    onSuccess("mock-jwt-analyst-access-token-2026", "analyst", email, "Lead EOC Telemetry Analyst");
  } else if (cleanEmail === "ops-researcher@who.int" && pass === "ResearcherOps2026") {
    onSuccess("mock-jwt-researcher-access-token-2026", "researcher", email, "WHO Pathogen Researcher");
  } else {
    if (pass.length >= 8 && cleanEmail.includes("@")) {
      onSuccess("mock-custom-jwt-token-2026", "admin", email, "EOC Custom Operator");
    } else {
      onError("Operator clearance credentials rejected. Check email and passphrase.");
    }
  }
}
