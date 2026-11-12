// src/pages/SettingsView.jsx
import React, { useState, useEffect, useCallback } from "react";

const API_BASE = "http://127.0.0.1:8000";

const PLATFORM_CONFIG = [
  {
    key:      "facebook",
    name:     "Facebook",
    icon:     "👍",
    color:    "bg-indigo-600",
    textColor:"text-indigo-600",
    borderColor: "border-indigo-200",
    bgLight:  "bg-indigo-50",
    scope:    "Pages, Posts, Analytics",
  },
  {
    key:      "instagram",
    name:     "Instagram",
    icon:     "📸",
    color:    "bg-pink-500",
    textColor:"text-pink-600",
    borderColor: "border-pink-200",
    bgLight:  "bg-pink-50",
    scope:    "via Facebook Page link",
  },
  {
    key:      "twitter",
    name:     "Twitter / X",
    icon:     "🐦",
    color:    "bg-blue-400",
    textColor:"text-blue-600",
    borderColor: "border-blue-200",
    bgLight:  "bg-blue-50",
    scope:    "Tweets, Read, Write",
  },
  {
    key:      "linkedin",
    name:     "LinkedIn",
    icon:     "💼",
    color:    "bg-blue-700",
    textColor:"text-blue-800",
    borderColor: "border-blue-300",
    bgLight:  "bg-blue-50",
    scope:    "Posts, Profile, Company",
  },
];

// ── Small status badge
const StatusBadge = ({ active }) =>
  active ? (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-green-100 text-green-700">
      <span className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
      Connected
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-gray-100 text-gray-500">
      <span className="w-1.5 h-1.5 rounded-full bg-gray-400" />
      Disconnected
    </span>
  );

// ─────────────────────────────────────────────────────────────
const SettingsView = () => {
  const [connections, setConnections]   = useState({});
  const [details, setDetails]           = useState({});   // extra user doc fields
  const [loading, setLoading]           = useState(true);
  const [refreshing, setRefreshing]     = useState(false);
  const [actionPlatform, setActionPlatform] = useState(null); // which platform is doing action

  // ── Load connection status + user details
  const loadConnections = useCallback(async (showRefresh = false) => {
    const token = localStorage.getItem("sm_token");
    if (!token) { setLoading(false); return; }

    if (showRefresh) setRefreshing(true);
    else setLoading(true);

    try {
      // 1) Connection booleans
      const res = await fetch(`${API_BASE}/api/auth/user/connections`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setConnections(data);

      // 2) /me for extra info (username, page name, connected_at etc.)
      const meRes = await fetch(`${API_BASE}/api/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (meRes.ok) {
        const me = await meRes.json();
        setDetails(me);
      }
    } catch (err) {
      console.error("Connection load failed:", err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    // Also read token from URL (after OAuth redirect)
    const params = new URLSearchParams(window.location.search);
    const tokenFromUrl = params.get("token");
    if (tokenFromUrl) {
      localStorage.setItem("sm_token", tokenFromUrl);
      window.history.replaceState({}, "", "/");
    }
    loadConnections();
  }, [loadConnections]);

  // ── Connect a platform
  const handleConnect = async (platform) => {
    const token = localStorage.getItem("sm_token") || "";
    const isConnected = !!connections[platform];

    // ── Disconnect flow
    if (isConnected) {
      const cfg = PLATFORM_CONFIG.find((p) => p.key === platform);
      if (!window.confirm(`${cfg?.name} disconnect করতে চান?\n\nএটি করলে ঐ platform-এ আর post যাবে না।`)) return;

      setActionPlatform(platform);
      try {
        const res = await fetch(`${API_BASE}/api/auth/${platform}/disconnect`, {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await res.json();
        if (data.success) {
          setConnections((prev) => ({ ...prev, [platform]: false }));
        } else {
          alert("Disconnect failed: " + (data.detail || "Unknown error"));
        }
      } catch (e) {
        alert("Error: " + e.message);
      } finally {
        setActionPlatform(null);
      }
      return;
    }

    // ── Connect flow
    if (platform === "instagram") {
      alert(
        "Instagram-এ সরাসরি connect করা যায় না।\n\n" +
        "Instagram আপনার Facebook Business Page-এর সাথে linked থাকলে\n" +
        "Facebook connect করলে Instagram auto-detect হবে।\n\n" +
        "Facebook Connect করুন।"
      );
      return;
    }

    const loginUrls = {
      facebook: `${API_BASE}/api/auth/facebook/login?token=${encodeURIComponent(token)}`,
      twitter:  `${API_BASE}/api/auth/twitter/login?token=${encodeURIComponent(token)}`,
      linkedin: `${API_BASE}/api/auth/linkedin/login?token=${encodeURIComponent(token)}`,
    };

    if (loginUrls[platform]) {
      window.location.href = loginUrls[platform];
    }
  };

  // ── Helper: get connected account handle/name from details
  const getHandle = (key) => {
    switch (key) {
      case "facebook":  return details.facebook_page_name  || details.facebook_page_id || null;
      case "twitter":   return details.twitter_username ? `@${details.twitter_username}` : details.twitter_name || null;
      case "linkedin":  return details.linkedin_name || details.linkedin_email || null;
      case "instagram": return details.instagram_username ? `@${details.instagram_username}` : null;
      default:          return null;
    }
  };

  const connectedCount = Object.values(connections).filter(Boolean).length;

  return (
    <div className="space-y-8 p-4 md:p-8">

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold text-gray-900">Settings & Accounts</h1>
          <p className="text-sm text-gray-500 mt-1">
            {loading ? "Loading..." : `${connectedCount} of ${PLATFORM_CONFIG.length} platforms connected`}
          </p>
        </div>
        <button
          onClick={() => loadConnections(true)}
          disabled={refreshing || loading}
          className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-semibold hover:bg-indigo-700 disabled:opacity-50 transition"
        >
          {refreshing ? "⏳ Refreshing..." : "🔄 Refresh"}
        </button>
      </div>

      {/* Connection Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {PLATFORM_CONFIG.map((cfg) => {
          const isConnected = !!connections[cfg.key];
          const handle      = getHandle(cfg.key);
          const isActing    = actionPlatform === cfg.key;

          return (
            <div
              key={cfg.key}
              className={`bg-white rounded-xl border-2 shadow-sm transition-all duration-200 ${
                isConnected ? cfg.borderColor : "border-gray-100"
              }`}
            >
              <div className="p-5">
                <div className="flex items-start justify-between">
                  {/* Icon + Name */}
                  <div className="flex items-center gap-3">
                    <div className={`w-11 h-11 rounded-full ${cfg.color} flex items-center justify-center text-xl shadow`}>
                      {cfg.icon}
                    </div>
                    <div>
                      <p className="font-bold text-gray-900">{cfg.name}</p>
                      <p className="text-xs text-gray-400">{cfg.scope}</p>
                    </div>
                  </div>
                  <StatusBadge active={isConnected} />
                </div>

                {/* Connected handle */}
                {isConnected && handle && (
                  <div className={`mt-3 px-3 py-2 rounded-lg ${cfg.bgLight} ${cfg.borderColor} border`}>
                    <p className="text-xs text-gray-500 font-medium">Connected as</p>
                    <p className={`text-sm font-semibold ${cfg.textColor} truncate`}>{handle}</p>
                  </div>
                )}

                {/* Instagram hint */}
                {cfg.key === "instagram" && !isConnected && (
                  <p className="mt-3 text-xs text-gray-400 italic">
                    Connect Facebook first → Instagram auto-detects
                  </p>
                )}

                {/* Action Button */}
                <button
                  onClick={() => handleConnect(cfg.key)}
                  disabled={isActing || loading}
                  className={`mt-4 w-full py-2 rounded-lg text-sm font-semibold transition ${
                    isActing
                      ? "bg-gray-200 text-gray-500 cursor-wait"
                      : isConnected
                        ? "bg-red-50 text-red-600 hover:bg-red-100 border border-red-200"
                        : cfg.key === "instagram"
                          ? "bg-gray-100 text-gray-500 cursor-not-allowed"
                          : `${cfg.color} text-white hover:opacity-90 shadow`
                  }`}
                >
                  {isActing
                    ? "⏳ Processing..."
                    : isConnected
                      ? "Disconnect"
                      : cfg.key === "instagram"
                        ? "Connect via Facebook"
                        : `Connect ${cfg.name}`}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* System Info Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">

        {/* Scheduler Status */}
        <div className="bg-white p-6 rounded-xl border shadow-sm">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">⚙️ System Status</h2>
          <div className="space-y-3">
            {[
              { label: "Backend API",      value: "Running",              ok: true  },
              { label: "APScheduler",      value: "Active (every 1 min)", ok: true  },
              { label: "Firebase",         value: "Connected",            ok: true  },
              { label: "Connected Accounts", value: `${connectedCount} platforms`, ok: connectedCount > 0 },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-between py-2 border-b border-gray-50 last:border-0">
                <span className="text-sm text-gray-600">{item.label}</span>
                <span className={`text-sm font-semibold ${item.ok ? "text-green-600" : "text-yellow-600"}`}>
                  {item.ok ? "✅" : "⚠️"} {item.value}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* App Info */}
        <div className="bg-white p-6 rounded-xl border shadow-sm">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">📋 App Info</h2>
          <div className="space-y-3 text-sm text-gray-600">
            <div className="flex justify-between border-b pb-2">
              <span>App Name</span>
              <span className="font-semibold text-gray-900">Social Master</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span>Version</span>
              <span className="font-semibold text-gray-900">2.0 Web</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span>University</span>
              <span className="font-semibold text-gray-900">BUBT — SDP-400</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span>Frontend</span>
              <span className="font-semibold text-gray-900">React + Vite</span>
            </div>
            <div className="flex justify-between">
              <span>Backend</span>
              <span className="font-semibold text-gray-900">FastAPI + Firebase</span>
            </div>
          </div>
        </div>
      </div>

    </div>
  );
};

export default SettingsView;
