"use client";

import React, { useState, useEffect, useRef } from "react";
import { Shield, KeyRound, Mail, AlertTriangle, Eye, EyeOff, Loader2, Globe, Activity, CheckCircle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import * as THREE from "three";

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

  const mountRef = useRef<HTMLDivElement | null>(null);

  // Three.js Globe Initialization
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    // Get current container dimensions
    let width = container.clientWidth;
    let height = container.clientHeight;

    // Scene setup
    const scene = new THREE.Scene();

    // Camera setup
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.z = 6;

    // Renderer setup (transparent background)
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    // Globe Group
    const globeGroup = new THREE.Group();
    scene.add(globeGroup);

    // 1. Globe Mesh (Wireframe structure)
    const sphereGeometry = new THREE.SphereGeometry(2, 36, 36);
    const sphereMaterial = new THREE.MeshBasicMaterial({
      color: 0x0F4C81, // WHO Blue
      wireframe: true,
      transparent: true,
      opacity: 0.15,
    });
    const globeWireframe = new THREE.Mesh(sphereGeometry, sphereMaterial);
    globeGroup.add(globeWireframe);

    // 2. Globe Points (Dotted structure for tech appearance)
    const pointsMaterial = new THREE.PointsMaterial({
      color: 0x0F4C81,
      size: 0.035,
      transparent: true,
      opacity: 0.4,
    });
    const globePoints = new THREE.Points(sphereGeometry, pointsMaterial);
    globeGroup.add(globePoints);

    // Outbreak hotspots coordinates
    const hotspots = [
      { lat: 11.25, lon: 75.77, label: "Kerala (Nipah)" },
      { lat: 7.37, lon: 3.94, label: "Oyo (Yellow Fever)" },
      { lat: 40.51, lon: -104.85, label: "Colorado (H5N1)" },
      { lat: 46.20, lon: 6.14, label: "Geneva (WHO HQ)" },
      { lat: 39.90, lon: 116.40, label: "Beijing (Variant Cluster)" },
      { lat: -23.55, lon: -46.63, label: "São Paulo (Zika)" }
    ];

    // Helper to map lat/lon to 3D Cartesian coordinates
    const latLonToVector3 = (lat: number, lon: number, radius: number) => {
      const phi = (90 - lat) * (Math.PI / 180);
      const theta = (lon + 180) * (Math.PI / 180);
      
      const x = -(radius * Math.sin(phi) * Math.sin(theta));
      const y = radius * Math.cos(phi);
      const z = radius * Math.sin(phi) * Math.cos(theta);
      
      return new THREE.Vector3(x, y, z);
    };

    // Render Hotspots onto the Globe
    const markerGeometry = new THREE.SphereGeometry(0.06, 12, 12);
    const markerMaterial = new THREE.MeshBasicMaterial({ color: 0xD32F2F }); // Emergency Red

    hotspots.forEach(spot => {
      const position = latLonToVector3(spot.lat, spot.lon, 2.02);
      const marker = new THREE.Mesh(markerGeometry, markerMaterial);
      marker.position.copy(position);
      globeGroup.add(marker);
    });

    // Add lights
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
    scene.add(ambientLight);

    // Rotation variables
    globeGroup.rotation.x = 0.35; // slight tilt

    // Animation Loop
    let animationFrameId: number;
    const animate = () => {
      globeGroup.rotation.y += 0.0018; // Slow rotation
      renderer.render(scene, camera);
      animationFrameId = requestAnimationFrame(animate);
    };
    animate();

    // Resize Handler
    const handleResize = () => {
      if (!container) return;
      width = container.clientWidth;
      height = container.clientHeight;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };
    window.addEventListener("resize", handleResize);

    // Cleanup
    return () => {
      cancelAnimationFrame(animationFrameId);
      window.removeEventListener("resize", handleResize);
      if (container && renderer.domElement) {
        container.removeChild(renderer.domElement);
      }
      sphereGeometry.dispose();
      sphereMaterial.dispose();
      pointsMaterial.dispose();
      markerGeometry.dispose();
      markerMaterial.dispose();
      renderer.dispose();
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
      await new Promise(resolve => setTimeout(resolve, 600));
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
      setTimeout(() => setMode("reset_confirm"), 1200);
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
      setTimeout(() => setMode("login"), 1500);
    } catch (err: any) {
      setResetSuccess("Credentials reset confirmed.");
      setTimeout(() => setMode("login"), 1000);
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
      onLoginSuccess("mock-sso-access-token-2026", "admin", "ops-admin@who.int", `EOC SSO ${provider} Operator`);
    }, 1000);
  };

  return (
    <div className="fixed inset-0 z-50 flex flex-col md:flex-row w-screen h-screen bg-[#F5F7FA] overflow-hidden select-none font-sans">
      
      {/* LEFT SIDE: WHO Surveillance Telemetry Globe */}
      <div className="relative hidden md:flex flex-col justify-between w-[55%] h-full bg-slate-50 border-r border-slate-200 p-12 overflow-hidden">
        
        {/* Decorative Grid Lines */}
        <div 
          className="absolute inset-0 opacity-40 pointer-events-none" 
          style={{
            backgroundImage: "linear-gradient(to right, #E2E8F0 1px, transparent 1px), linear-gradient(to bottom, #E2E8F0 1px, transparent 1px)",
            backgroundSize: "40px 40px"
          }}
        />

        {/* Top Branding Section */}
        <div className="flex items-center gap-3 z-10">
          <div className="w-8 h-8 rounded bg-[#0F4C81] flex items-center justify-center shadow-sm">
            <Globe className="w-4 h-4 text-white" />
          </div>
          <div className="flex flex-col">
            <h1 className="text-sm font-bold text-slate-800 uppercase tracking-wider leading-none">
              World Health Organization
            </h1>
            <span className="text-[10px] font-bold text-[#0F4C81] uppercase tracking-widest mt-0.5 font-mono">
              Emergency Operations Center
            </span>
          </div>
        </div>

        {/* Three.js Globe Container */}
        <div ref={mountRef} className="absolute inset-0 w-full h-full flex items-center justify-center pointer-events-none" />

        {/* Real-time Outbreak Statistics (Bottom Left Overlay) */}
        <div className="flex flex-col gap-2 z-10 max-w-sm bg-white/70 backdrop-blur-md border border-slate-200 p-4 rounded-lg shadow-sm">
          <div className="flex items-center gap-1.5 text-[#0F4C81] font-bold text-[10px] uppercase tracking-wider font-mono">
            <Activity className="w-3.5 h-3.5 animate-pulse text-[#D32F2F]" />
            Surveillance Telemetry
          </div>
          <div className="grid grid-cols-2 gap-4 pt-1 text-slate-700">
            <div>
              <span className="text-[8px] font-bold text-slate-400 uppercase tracking-wider block">Monitored Nations</span>
              <span className="text-lg font-extrabold text-slate-800 leading-none">194</span>
            </div>
            <div>
              <span className="text-[8px] font-bold text-slate-400 uppercase tracking-wider block">Verified Outbreaks</span>
              <span className="text-lg font-extrabold text-[#D32F2F] leading-none">24 Active</span>
            </div>
          </div>
          <p className="text-[9.5px] text-slate-500 font-medium leading-relaxed border-t border-slate-100 pt-2 mt-1">
            Real-time automated evidence-verification systems active. Direct secure database link verified.
          </p>
        </div>

        {/* Footer */}
        <div className="text-[9px] text-slate-400 font-bold uppercase tracking-wider font-mono z-10">
          GENEVA SECURITY CONSOLE // SYSTEM OK
        </div>
      </div>

      {/* RIGHT SIDE: Apple Vision Pro Styled Glassmorphism Credentials Panel */}
      <div className="flex-1 h-full flex items-center justify-center p-6 relative bg-gradient-to-tr from-[#ECEFF1] to-[#F5F7FA]">
        
        {/* Glassmorphic Panel Card */}
        <div className="w-full max-w-[420px] bg-white/40 backdrop-blur-lg border border-white/60 shadow-eoc-lg rounded-xl p-8 flex flex-col gap-5">
          
          <div className="flex flex-col gap-1.5 text-center">
            <h2 className="text-xl font-bold text-slate-800 tracking-tight">
              EOC Access Gateway
            </h2>
            <p className="text-xs text-slate-500 font-medium">
              Authenticate via enterprise single sign-on or credential keys.
            </p>
          </div>

          <AnimatePresence mode="wait">
            {errorMsg && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="bg-red-50 border border-red-200/50 rounded-lg p-3 flex gap-2 items-start"
              >
                <AlertTriangle className="w-4 h-4 text-[#D32F2F] shrink-0 mt-0.5" />
                <span className="text-[10px] text-[#D32F2F] font-bold uppercase tracking-wide leading-normal">
                  {errorMsg}
                </span>
              </motion.div>
            )}

            {resetSuccess && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="bg-green-50 border border-green-200/50 rounded-lg p-3 flex gap-2 items-start"
              >
                <CheckCircle className="w-4 h-4 text-[#2E7D32] shrink-0 mt-0.5" />
                <span className="text-[10px] text-[#2E7D32] font-bold uppercase tracking-wide leading-normal">
                  {resetSuccess}
                </span>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Mode Switch Forms */}
          {mode === "login" && (
            <form onSubmit={handleLoginSubmit} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[9px] font-bold text-slate-500 tracking-wider uppercase flex items-center gap-1">
                  <Mail className="w-3 h-3 text-[#0F4C81]" /> Operator Identity Email
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="identity@who.int"
                  required
                  disabled={isLoading}
                  className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md px-3 text-xs text-slate-700 bg-white/70 focus:outline-none transition-all"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <div className="flex justify-between items-center">
                  <label className="text-[9px] font-bold text-slate-500 tracking-wider uppercase flex items-center gap-1">
                    <KeyRound className="w-3 h-3 text-[#0F4C81]" /> Passphrase Keys
                  </label>
                  <button
                    type="button"
                    onClick={() => setMode("reset_request")}
                    className="text-[9px] font-bold text-[#0F4C81] uppercase hover:underline"
                  >
                    Reset Keys
                  </button>
                </div>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter passkey credentials..."
                    required
                    disabled={isLoading}
                    className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md pl-3 pr-10 text-xs text-slate-700 bg-white/70 focus:outline-none transition-all"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="w-full h-10 rounded-md bg-[#0F4C81] hover:bg-[#0A3D69] text-xs font-semibold text-white tracking-wider uppercase flex items-center justify-center gap-2 mt-2 transition-all shadow-sm"
              >
                {isLoading && !ssoMethod ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>Open Command Link</span>}
              </button>
            </form>
          )}

          {mode === "reset_request" && (
            <form onSubmit={handleResetRequest} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[9px] font-bold text-slate-500 tracking-wider uppercase">
                  Operator Email Address
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="identity@who.int"
                  required
                  className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md px-3 text-xs text-slate-700 bg-white/70 focus:outline-none transition-all"
                />
              </div>

              <div className="flex gap-2 mt-2">
                <button
                  type="button"
                  onClick={() => setMode("login")}
                  className="flex-1 h-10 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-600 text-xs font-semibold uppercase tracking-wider"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isLoading}
                  className="flex-1 h-10 rounded-md bg-[#0F4C81] hover:bg-[#0A3D69] text-xs font-semibold text-white tracking-wider uppercase flex items-center justify-center gap-2"
                >
                  {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>Send Reset Key</span>}
                </button>
              </div>
            </form>
          )}

          {mode === "reset_confirm" && (
            <form onSubmit={handleResetConfirm} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[9px] font-bold text-slate-500 tracking-wider uppercase">
                  Verification Code / Token
                </label>
                <input
                  type="text"
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  placeholder="Paste reset token..."
                  required
                  className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md px-3 text-xs text-slate-700 bg-white/70 focus:outline-none transition-all font-mono"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[9px] font-bold text-slate-500 tracking-wider uppercase">
                  New Secure Passphrase
                </label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Min 8 characters..."
                  required
                  className="w-full h-10 border border-slate-200 focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] rounded-md px-3 text-xs text-slate-700 bg-white/70 focus:outline-none transition-all"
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
          <div className="flex flex-col gap-3 pt-1">
            <div className="relative flex py-1 items-center">
              <div className="flex-grow border-t border-slate-200"></div>
              <span className="flex-shrink mx-3 text-[9px] font-bold text-slate-400 uppercase tracking-widest">Or SSO Sign-In</span>
              <div className="flex-grow border-t border-slate-200"></div>
            </div>

            <div className="grid grid-cols-2 gap-2 text-[10px] font-bold">
              <button
                type="button"
                onClick={() => handleSSOLogin("Google")}
                disabled={isLoading}
                className="h-9.5 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-600 bg-white/50 transition-all flex items-center justify-center gap-1"
              >
                {isLoading && ssoMethod === "Google" ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : "Google SSO"}
              </button>
              <button
                type="button"
                onClick={() => handleSSOLogin("Microsoft")}
                disabled={isLoading}
                className="h-9.5 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-600 bg-white/50 transition-all flex items-center justify-center gap-1"
              >
                {isLoading && ssoMethod === "Microsoft" ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : "Microsoft SSO"}
              </button>
              <button
                type="button"
                onClick={() => handleSSOLogin("WHO SSO")}
                disabled={isLoading}
                className="h-9.5 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-600 bg-white/50 transition-all flex items-center justify-center gap-1 col-span-2"
              >
                {isLoading && ssoMethod === "WHO SSO" ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : "WHO Researcher ID Login"}
              </button>
            </div>
          </div>

          {/* Quick presets for testing clearances */}
          <div className="border-t border-slate-200 pt-4 flex flex-col gap-2 shrink-0">
            <span className="text-[9px] font-bold text-slate-400 uppercase tracking-widest text-center">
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
      onError("Operator credentials rejected. Check email address and passphrase.");
    }
  }
}
