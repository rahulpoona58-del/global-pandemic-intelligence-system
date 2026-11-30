"use client";

import React, { useState, useEffect, useRef } from "react";
import { Shield, KeyRound, Mail, AlertTriangle, Eye, EyeOff, Loader2, Globe, Activity, CheckCircle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import * as THREE from "three";
import { fetchEOC, getApiBaseUrl } from "@/lib/api";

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

  const [resetToken, setResetToken] = useState<string>("");
  const [newPassword, setNewPassword] = useState<string>("");
  const [resetSuccess, setResetSuccess] = useState<string>("");

  const [backendStatus, setBackendStatus] = useState<"CHECKING" | "ONLINE" | "OFFLINE">("CHECKING");
  const [liveStats, setLiveStats] = useState<{ countries: number | null; activeAlerts: number | null }>({
    countries: null,
    activeAlerts: null,
  });

  const mountRef = useRef<HTMLDivElement | null>(null);

  // Probe actual backend status and real counts (never display fabricated fallback counts)
  useEffect(() => {
    let active = true;
    const probe = async () => {
      try {
        const health = await fetchEOC<any>("/api/health");
        if (!active) return;
        setBackendStatus(health?.status === "OPERATIONAL" ? "ONLINE" : "OFFLINE");
        const [countries, alerts] = await Promise.all([
          fetchEOC<any[]>("/api/countries").catch(() => null),
          fetchEOC<any[]>("/api/alerts?limit=100").catch(() => null),
        ]);
        if (!active) return;
        setLiveStats({
          countries: Array.isArray(countries) ? countries.length : null,
          activeAlerts: Array.isArray(alerts) ? alerts.filter((a) => !a.is_resolved).length : null,
        });
      } catch {
        if (active) setBackendStatus("OFFLINE");
      }
    };
    probe();
    return () => {
      active = false;
    };
  }, []);

  // Three.js Dark Navy Wireframe Globe
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    let width = container.clientWidth;
    let height = container.clientHeight;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.z = 6;

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    const globeGroup = new THREE.Group();
    scene.add(globeGroup);

    const sphereGeometry = new THREE.SphereGeometry(2, 36, 36);
    const sphereMaterial = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      wireframe: true,
      transparent: true,
      opacity: 0.18,
    });
    globeGroup.add(new THREE.Mesh(sphereGeometry, sphereMaterial));

    const pointsMaterial = new THREE.PointsMaterial({
      color: 0x38bdf8,
      size: 0.035,
      transparent: true,
      opacity: 0.45,
    });
    globeGroup.add(new THREE.Points(sphereGeometry, pointsMaterial));

    const coords = [
      { lat: 37.09, lon: -95.71 },
      { lat: 20.59, lon: 78.96 },
      { lat: 55.37, lon: -3.43 },
      { lat: -14.23, lon: -51.92 },
      { lat: 35.86, lon: 104.19 },
      { lat: 36.2, lon: 138.25 },
    ];
    const latLonToVector3 = (lat: number, lon: number, radius: number) => {
      const phi = (90 - lat) * (Math.PI / 180);
      const theta = (lon + 180) * (Math.PI / 180);
      return new THREE.Vector3(
        -(radius * Math.sin(phi) * Math.sin(theta)),
        radius * Math.cos(phi),
        radius * Math.sin(phi) * Math.cos(theta)
      );
    };
    const markerGeo = new THREE.SphereGeometry(0.055, 12, 12);
    const markerMat = new THREE.MeshBasicMaterial({ color: 0xf43f5e });
    coords.forEach((c) => {
      const marker = new THREE.Mesh(markerGeo, markerMat);
      marker.position.copy(latLonToVector3(c.lat, c.lon, 2.02));
      globeGroup.add(marker);
    });

    scene.add(new THREE.AmbientLight(0xffffff, 0.7));
    globeGroup.rotation.x = 0.32;

    let animId: number;
    const animate = () => {
      globeGroup.rotation.y += 0.0016;
      renderer.render(scene, camera);
      animId = requestAnimationFrame(animate);
    };
    animate();

    const onResize = () => {
      if (!container) return;
      width = container.clientWidth;
      height = container.clientHeight;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };
    window.addEventListener("resize", onResize);

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener("resize", onResize);
      if (container && renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
      sphereGeometry.dispose();
      sphereMaterial.dispose();
      pointsMaterial.dispose();
      markerGeo.dispose();
      markerMat.dispose();
      renderer.dispose();
    };
  }, []);

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) return;
    setIsLoading(true);
    setErrorMsg("");

    try {
      const data = await fetchEOC<any>("/api/auth/login", undefined, {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      onLoginSuccess(data.access_token, data.role, data.email, data.full_name || "EOC Commander");
    } catch (err: any) {
      setErrorMsg(err?.message || `Unable to reach authentication server at ${getApiBaseUrl()}.`);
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
      const data = await fetchEOC<any>("/api/auth/password-reset-request", undefined, {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      if (data.reset_token) {
        setResetToken(data.reset_token);
        setMode("reset_confirm");
      }
      setResetSuccess(data.message || "Password reset request submitted.");
    } catch (err: any) {
      setErrorMsg(err?.message || "Password reset request failed.");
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
      await fetchEOC<any>("/api/auth/password-reset-confirm", undefined, {
        method: "POST",
        body: JSON.stringify({ token: resetToken, new_password: newPassword }),
      });
      setResetSuccess("Credentials reset confirmed. Please sign in with your new password.");
      setTimeout(() => setMode("login"), 1200);
    } catch (err: any) {
      setErrorMsg(err?.message || "Reset confirmation failed.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full flex flex-col md:flex-row bg-[#060D1A] text-slate-100 font-sans">
      {/* LEFT PANEL: Dark Navy WHO Telemetry Globe */}
      <div className="relative hidden md:flex flex-col justify-between w-[54%] min-h-screen bg-[#071021] border-r border-[#1E2E4A] p-10 overflow-hidden">
        <div
          className="absolute inset-0 opacity-30 pointer-events-none"
          style={{
            backgroundImage:
              "linear-gradient(to right, #1E2E4A 1px, transparent 1px), linear-gradient(to bottom, #1E2E4A 1px, transparent 1px)",
            backgroundSize: "44px 44px",
          }}
        />

        <div className="flex items-center gap-3 z-10">
          <div className="w-9 h-9 rounded-lg bg-sky-500/20 border border-sky-400/40 flex items-center justify-center">
            <Globe className="w-5 h-5 text-sky-400" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-slate-100 uppercase tracking-wider">
              World Health Organization Style EOC
            </h1>
            <span className="text-[10px] font-bold text-sky-400 uppercase tracking-widest tech-mono">
              Global Pandemic Intelligence Command Center
            </span>
          </div>
        </div>

        <div ref={mountRef} className="absolute inset-0 w-full h-full pointer-events-none" />

        <div className="z-10 max-w-md bg-[#0B1526]/90 backdrop-blur-md border border-[#1E2E4A] p-5 rounded-xl shadow-2xl">
          <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider tech-mono mb-3">
            <span className="flex items-center gap-1.5 text-sky-400">
              <Activity className="w-3.5 h-3.5" /> Live Backend Gateway
            </span>
            <span
              className={`px-2 py-0.5 rounded border ${
                backendStatus === "ONLINE"
                  ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-300"
                  : backendStatus === "CHECKING"
                  ? "bg-amber-500/15 border-amber-500/40 text-amber-300"
                  : "bg-rose-500/15 border-rose-500/40 text-rose-300"
              }`}
            >
              {backendStatus}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-4 pt-1">
            <div>
              <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block">
                Registered Countries
              </span>
              <span className="text-xl font-extrabold text-slate-100 tech-mono">
                {liveStats.countries !== null ? liveStats.countries : "—"}
              </span>
            </div>
            <div>
              <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block">
                Active System Alerts
              </span>
              <span className="text-xl font-extrabold text-rose-400 tech-mono">
                {liveStats.activeAlerts !== null ? liveStats.activeAlerts : "—"}
              </span>
            </div>
          </div>

          <p className="text-[11px] text-slate-400 leading-relaxed border-t border-[#1E2E4A] pt-3 mt-3">
            Verified surveillance ingestion, transparent risk scoring, statistical ML projections, and retrieval-grounded advisory console.
          </p>
        </div>

        <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider tech-mono z-10">
          API GATEWAY // {getApiBaseUrl() || "SAME-ORIGIN (/api)"}
        </div>
      </div>

      {/* RIGHT PANEL: Dark Charcoal Authentication Form */}
      <div className="flex-1 min-h-screen flex items-center justify-center p-6 bg-[#060D1A]">
        <div className="w-full max-w-[420px] bg-[#0B1526] border border-[#1E2E4A] shadow-2xl rounded-xl p-7 flex flex-col gap-5">
          <div className="flex flex-col gap-1 text-center">
            <div className="mx-auto w-10 h-10 rounded-lg bg-sky-500/15 border border-sky-400/30 flex items-center justify-center mb-1">
              <Shield className="w-5 h-5 text-sky-400" />
            </div>
            <h2 className="text-lg font-bold text-slate-100 tracking-tight">EOC Access Gateway</h2>
            <p className="text-xs text-slate-400">
              Authenticate with authorized backend operator credentials.
            </p>
          </div>

          <AnimatePresence mode="wait">
            {errorMsg && (
              <motion.div
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                className="bg-rose-500/10 border border-rose-500/40 rounded-lg p-3 flex gap-2 items-start"
              >
                <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                <span className="text-xs text-rose-300 font-medium leading-snug">{errorMsg}</span>
              </motion.div>
            )}
            {resetSuccess && (
              <motion.div
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                className="bg-emerald-500/10 border border-emerald-500/40 rounded-lg p-3 flex gap-2 items-start"
              >
                <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <span className="text-xs text-emerald-300 font-medium leading-snug">{resetSuccess}</span>
              </motion.div>
            )}
          </AnimatePresence>

          {mode === "login" && (
            <form onSubmit={handleLoginSubmit} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-400 tracking-wider uppercase flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-sky-400" /> Operator Identity Email
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ops-admin@who.int"
                  required
                  disabled={isLoading}
                  className="w-full h-10 bg-[#111E33] border border-[#1E2E4A] focus:border-sky-400 rounded-lg px-3 text-xs text-slate-100 placeholder-slate-500 focus:outline-none transition-all"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <div className="flex justify-between items-center">
                  <label className="text-[10px] font-bold text-slate-400 tracking-wider uppercase flex items-center gap-1.5">
                    <KeyRound className="w-3.5 h-3.5 text-sky-400" /> Passphrase
                  </label>
                  <button
                    type="button"
                    onClick={() => setMode("reset_request")}
                    className="text-[10px] font-semibold text-sky-400 hover:text-sky-300"
                  >
                    Reset Passphrase
                  </button>
                </div>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter operator passphrase..."
                    required
                    disabled={isLoading}
                    className="w-full h-10 bg-[#111E33] border border-[#1E2E4A] focus:border-sky-400 rounded-lg pl-3 pr-10 text-xs text-slate-100 placeholder-slate-500 focus:outline-none transition-all"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="w-full h-10 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white tracking-wider uppercase flex items-center justify-center gap-2 transition-all"
              >
                {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>Authenticate Command Link</span>}
              </button>
            </form>
          )}

          {mode === "reset_request" && (
            <form onSubmit={handleResetRequest} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-400 tracking-wider uppercase">
                  Operator Email Address
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ops-admin@who.int"
                  required
                  className="w-full h-10 bg-[#111E33] border border-[#1E2E4A] focus:border-sky-400 rounded-lg px-3 text-xs text-slate-100 placeholder-slate-500 focus:outline-none"
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setMode("login")}
                  className="flex-1 h-10 rounded-lg border border-[#1E2E4A] hover:bg-[#111E33] text-slate-300 text-xs font-semibold uppercase"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isLoading}
                  className="flex-1 h-10 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white uppercase flex items-center justify-center"
                >
                  {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Request Reset"}
                </button>
              </div>
            </form>
          )}

          {mode === "reset_confirm" && (
            <form onSubmit={handleResetConfirm} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-400 tracking-wider uppercase">
                  Reset Token
                </label>
                <input
                  type="text"
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  required
                  className="w-full h-10 bg-[#111E33] border border-[#1E2E4A] rounded-lg px-3 text-xs text-slate-100 tech-mono focus:outline-none focus:border-sky-400"
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] font-bold text-slate-400 tracking-wider uppercase">
                  New Passphrase
                </label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                  className="w-full h-10 bg-[#111E33] border border-[#1E2E4A] rounded-lg px-3 text-xs text-slate-100 focus:outline-none focus:border-sky-400"
                />
              </div>
              <button
                type="submit"
                disabled={isLoading}
                className="w-full h-10 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white uppercase"
              >
                {isLoading ? "Updating..." : "Confirm New Passphrase"}
              </button>
            </form>
          )}

          <div className="border-t border-[#1E2E4A] pt-4 text-center">
            <span className="text-[10px] text-slate-500">
              Sign in with operator credentials provisioned in your backend database.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
