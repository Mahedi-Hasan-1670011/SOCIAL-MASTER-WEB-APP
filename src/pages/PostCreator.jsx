// src/pages/PostCreator.jsx
import React, { useState, useEffect } from "react";

// Platform config
const PLATFORMS = [
  { key: "twitter",   label: "Twitter",   icon: "🐦", color: "bg-blue-400",   maxChars: 280 },
  { key: "facebook",  label: "Facebook",  icon: "👍", color: "bg-indigo-600", maxChars: 63206 },
  { key: "linkedin",  label: "LinkedIn",  icon: "💼", color: "bg-blue-700",   maxChars: 3000 },
  { key: "instagram", label: "Instagram", icon: "📸", color: "bg-pink-500",   maxChars: 2200 },
];

const toYYYYMMDD = (v) => {
  if (typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
  if (typeof v === "string" && /^\d{1,2}\/\d{1,2}\/\d{4}$/.test(v)) {
    const [mm, dd, yyyy] = v.split("/");
    return `${yyyy}-${mm.padStart(2, "0")}-${dd.padStart(2, "0")}`;
  }
  if (v instanceof Date && !isNaN(v.getTime())) {
    const yyyy = v.getFullYear();
    const mm = String(v.getMonth() + 1).padStart(2, "0");
    const dd = String(v.getDate()).padStart(2, "0");
    return `${yyyy}-${mm}-${dd}`;
  }
  return v;
};

const PostCreator = ({ setNav, refreshScheduledPosts }) => {
  const [postContent, setPostContent]     = useState("");
  const [mediaFile, setMediaFile]         = useState(null);
  const [mediaPreview, setMediaPreview]   = useState(null);
  const [selectedPlatforms, setSelectedPlatforms] = useState([]);
  const [scheduleDate, setScheduleDate]   = useState("");
  const [scheduleTime, setScheduleTime]   = useState("");
  const [connections, setConnections]     = useState({});
  const [loadingConn, setLoadingConn]     = useState(true);
  const [posting, setPosting]             = useState(false);

  // ── Load real connections on mount
  useEffect(() => {
    const token = localStorage.getItem("sm_token");
    if (!token) { setLoadingConn(false); return; }

    fetch("http://127.0.0.1:8000/api/auth/user/connections", {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then((data) => {
        setConnections(data);
        // Auto-select all connected platforms
        const connected = PLATFORMS
          .filter((p) => data[p.key])
          .map((p) => p.key);
        setSelectedPlatforms(connected);
      })
      .catch((e) => console.error("Connection load failed:", e))
      .finally(() => setLoadingConn(false));
  }, []);

  // ── Platform toggle (only connected ones)
  const handlePlatformToggle = (key) => {
    if (!connections[key]) return; // can't toggle disconnected
    setSelectedPlatforms((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  };

  // ── Media file select + preview
  const handleMediaChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setMediaFile(file);
    const url = URL.createObjectURL(file);
    setMediaPreview(url);
  };

  const handleRemoveMedia = () => {
    setMediaFile(null);
    if (mediaPreview) URL.revokeObjectURL(mediaPreview);
    setMediaPreview(null);
  };

  // ── Submit: post now or schedule
  const handleSubmitPost = async (isImmediate = false) => {
    if (!postContent.trim()) { alert("Post content লিখুন।"); return; }
    if (selectedPlatforms.length === 0) { alert("কমপক্ষে একটি platform select করুন।"); return; }

    const token = localStorage.getItem("sm_token");
    if (!token) { alert("You are not logged in."); return; }

    setPosting(true);
    try {
      const formData = new FormData();
      formData.append("content", postContent);
      formData.append("platforms", selectedPlatforms.join(","));
      if (mediaFile) formData.append("media", mediaFile);

      if (isImmediate) {
        const res = await fetch("http://127.0.0.1:8000/api/social-post/publish", {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
          body: formData,
        });
        const data = await res.json();
        if (data.success) {
          alert(`🚀 Post published to: ${(data.platforms || []).join(", ") || "platforms"}`);
          resetForm();
          setNav("dashboard");
        } else {
          alert("❌ Publish failed: " + (data.detail || JSON.stringify(data)));
        }
      } else {
        if (!scheduleDate || !scheduleTime) { alert("Schedule date ও time দিন।"); return; }
        formData.append("schedule_date", toYYYYMMDD(scheduleDate));
        formData.append("schedule_time", scheduleTime);
        formData.append("tz_offset_min", String(new Date().getTimezoneOffset()));

        const res = await fetch("http://127.0.0.1:8000/api/scheduler/add", {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
          body: formData,
        });
        const data = await res.json();
        if (data.success && data.scheduled) {
          alert(`⏰ Post scheduled for ${scheduleDate} ${scheduleTime}`);
          resetForm();
          await refreshScheduledPosts?.();
          setNav("calendar");
        } else {
          alert("❌ Schedule failed: " + (data.detail || JSON.stringify(data)));
        }
      }
    } catch (err) {
      console.error(err);
      alert("🔥 Error: " + err.message);
    } finally {
      setPosting(false);
    }
  };

  const resetForm = () => {
    setPostContent("");
    handleRemoveMedia();
    setScheduleDate("");
    setScheduleTime("");
  };

  // ── Character limit for the most restrictive selected platform
  const minLimit = selectedPlatforms.length > 0
    ? Math.min(...selectedPlatforms.map((k) => PLATFORMS.find((p) => p.key === k)?.maxChars ?? 99999))
    : 63206;
  const charCount = postContent.length;
  const overLimit = charCount > minLimit;

  const connectedCount = Object.values(connections).filter(Boolean).length;

  return (
    <div className="space-y-8 p-4 md:p-8">
      <h1 className="text-3xl font-extrabold text-gray-900">Create & Schedule Post</h1>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* ── LEFT: Content + Media + Platforms ── */}
        <div className="lg:col-span-2 space-y-6">

          {/* Content */}
          <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
            <h2 className="text-xl font-semibold mb-3 text-gray-800">Post Content</h2>
            <textarea
              className={`w-full min-h-[160px] p-3 border rounded-lg resize-none text-gray-800 focus:outline-none focus:ring-2 ${
                overLimit ? "border-red-400 focus:ring-red-300" : "border-gray-300 focus:ring-indigo-300"
              }`}
              placeholder="লিখুন আপনার post content..."
              value={postContent}
              onChange={(e) => setPostContent(e.target.value)}
            />
            <div className={`text-right text-xs mt-1 font-medium ${overLimit ? "text-red-500" : "text-gray-400"}`}>
              {charCount} / {minLimit} chars
              {overLimit && <span className="ml-2">⚠️ Character limit exceeded!</span>}
            </div>
          </div>

          {/* Media Upload */}
          <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
            <h2 className="text-xl font-semibold mb-3 text-gray-800">Media Upload</h2>

            {mediaPreview ? (
              <div className="relative">
                {mediaFile?.type?.startsWith("video/") ? (
                  <video src={mediaPreview} controls className="w-full max-h-64 rounded-lg object-contain bg-black" />
                ) : (
                  <img src={mediaPreview} alt="Preview" className="w-full max-h-64 rounded-lg object-contain bg-gray-100" />
                )}
                <button
                  onClick={handleRemoveMedia}
                  className="absolute top-2 right-2 bg-red-500 text-white text-xs px-2 py-1 rounded-full hover:bg-red-600"
                >
                  ✕ Remove
                </button>
                <p className="text-xs text-gray-500 mt-2 text-center">{mediaFile?.name}</p>
              </div>
            ) : (
              <label className="flex flex-col items-center justify-center h-28 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer bg-gray-50 hover:bg-indigo-50 hover:border-indigo-400 transition">
                <input type="file" accept="image/*,video/*" className="hidden" onChange={handleMediaChange} />
                <span className="text-3xl mb-1">📎</span>
                <p className="text-gray-500 text-sm">Click to upload image or video</p>
                <p className="text-gray-400 text-xs">JPG, PNG, GIF, MP4 supported</p>
              </label>
            )}
          </div>

          {/* Select Platforms */}
          <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-gray-800">Select Platforms</h2>
              {loadingConn ? (
                <span className="text-xs text-gray-400 animate-pulse">Loading...</span>
              ) : (
                <span className="text-xs text-gray-500">
                  {connectedCount} account{connectedCount !== 1 ? "s" : ""} connected
                </span>
              )}
            </div>

            {loadingConn ? (
              <div className="flex gap-3">
                {[1,2,3,4].map(i => (
                  <div key={i} className="h-10 w-28 bg-gray-200 rounded-full animate-pulse" />
                ))}
              </div>
            ) : connectedCount === 0 ? (
              <div className="text-center py-6 border-2 border-dashed border-gray-200 rounded-lg">
                <p className="text-gray-500 text-sm">কোনো platform connect করা নেই।</p>
                <button
                  onClick={() => setNav("settings")}
                  className="mt-2 text-indigo-600 text-sm font-semibold hover:underline"
                >
                  ⚙️ Settings-এ যান → Connect করুন
                </button>
              </div>
            ) : (
              <div className="flex flex-wrap gap-3">
                {PLATFORMS.map((p) => {
                  const isConnected = !!connections[p.key];
                  const isSelected  = selectedPlatforms.includes(p.key);
                  return (
                    <button
                      key={p.key}
                      onClick={() => handlePlatformToggle(p.key)}
                      disabled={!isConnected}
                      title={!isConnected ? `${p.label} connected নেই — Settings-এ যান` : ""}
                      className={`flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold transition-all
                        ${!isConnected
                          ? "bg-gray-100 text-gray-400 cursor-not-allowed opacity-50"
                          : isSelected
                            ? `${p.color} text-white ring-2 ring-offset-1 ring-indigo-400 shadow-md`
                            : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                        }`}
                    >
                      <span>{p.icon}</span>
                      <span>{p.label}</span>
                      {!isConnected && <span className="text-xs">(disconnected)</span>}
                      {isConnected && isSelected && <span className="text-xs">✓</span>}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* ── RIGHT: Schedule + Buttons + Preview ── */}
        <div className="space-y-6">

          {/* Scheduling */}
          <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-100">
            <h2 className="text-xl font-semibold mb-4 text-gray-800">⏰ Scheduling</h2>
            <div className="space-y-3">
              <div>
                <label className="text-xs font-medium text-gray-500 mb-1 block">Date</label>
                <input
                  type="date"
                  value={scheduleDate}
                  min={new Date().toISOString().split("T")[0]}
                  onChange={(e) => setScheduleDate(e.target.value)}
                  className="w-full p-2 border border-gray-300 rounded-lg text-gray-800 focus:ring-2 focus:ring-indigo-300 focus:outline-none"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-gray-500 mb-1 block">Time</label>
                <input
                  type="time"
                  value={scheduleTime}
                  onChange={(e) => setScheduleTime(e.target.value)}
                  className="w-full p-2 border border-gray-300 rounded-lg text-gray-800 focus:ring-2 focus:ring-indigo-300 focus:outline-none"
                />
              </div>
            </div>
            <p className="mt-3 text-xs text-green-600 font-medium">✅ Scheduler active — runs every minute</p>
          </div>

          {/* Action Buttons */}
          <div className="space-y-3">
            <button
              onClick={() => handleSubmitPost(true)}
              disabled={posting || overLimit || selectedPlatforms.length === 0}
              className="w-full px-4 py-3 bg-green-600 text-white rounded-xl font-bold text-base hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
            >
              {posting ? "⏳ Publishing..." : "🚀 Post Now"}
            </button>
            <button
              onClick={() => handleSubmitPost(false)}
              disabled={posting || overLimit || selectedPlatforms.length === 0}
              className="w-full px-4 py-3 bg-indigo-600 text-white rounded-xl font-bold text-base hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
            >
              {posting ? "⏳ Scheduling..." : "📅 Schedule Post"}
            </button>
            <button
              onClick={resetForm}
              className="w-full px-4 py-2 bg-gray-100 text-gray-600 rounded-xl font-medium text-sm hover:bg-gray-200 transition"
            >
              🗑️ Clear
            </button>
          </div>

          {/* Live Preview */}
          <div className="bg-gray-50 p-5 rounded-xl shadow border border-gray-200">
            <h2 className="text-base font-semibold mb-3 text-gray-700">👁️ Live Preview</h2>
            {postContent ? (
              <p className="whitespace-pre-line text-sm text-gray-800 leading-relaxed">{postContent}</p>
            ) : (
              <p className="text-gray-400 text-sm italic">Post content এখানে দেখাবে...</p>
            )}
            {mediaPreview && (
              <img src={mediaPreview} alt="preview" className="mt-3 w-full max-h-40 object-cover rounded-lg" />
            )}
            {selectedPlatforms.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1">
                {selectedPlatforms.map((k) => {
                  const p = PLATFORMS.find((pl) => pl.key === k);
                  return (
                    <span key={k} className={`text-xs px-2 py-0.5 rounded-full text-white ${p?.color}`}>
                      {p?.icon} {p?.label}
                    </span>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default PostCreator;
