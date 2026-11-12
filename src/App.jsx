// src/App.jsx — Main router/layout only
import React, { useState, useEffect } from "react";
import {
  collection, query, where, orderBy, onSnapshot,
} from "firebase/firestore";
import { db } from "./firebaseConfig";

// ── Icons
import {
  LayoutDashboard, Calendar, Edit3, Settings,
  User, XCircle, Menu, LogOut,
} from "./components/icons";

// ── Pages
import Dashboard    from "./pages/Dashboard";
import PostCreator  from "./pages/PostCreator";
import CalendarView from "./pages/CalendarView";
import ProfileView  from "./pages/ProfileView";
import SettingsView from "./pages/SettingsView";
import LandingPage  from "./pages/LandingPage";
import AuthView     from "./pages/AuthView";

// ─────────────────────────────────────────────────────
const App = () => {
  const [initialAuthType, setInitialAuthType] = useState("login");

  // ✅ Token থাকলে সরাসরি 'app' mode — refresh করলেও landing-এ যাবে না
  const hasToken = !!localStorage.getItem("sm_token");
  const [mode, setMode]   = useState(hasToken ? "app" : "landing");
  const [authChecked, setAuthChecked] = useState(!hasToken); // token না থাকলে check দরকার নেই

  const [nav, setNav]               = useState("dashboard");
  const [scheduledPosts, setScheduledPosts] = useState([]);
  const [isSidebarOpen, setIsSidebarOpen]   = useState(false);
  const [userProfile, setUserProfile] = useState({
    name: "Guest User",
    email: "guest@socialmaster.com",
    profilePicUrl: null,
    phone: "555-010-0000",
    dateOfBirth: "1990-01-01",
  });
  const [postHistory, setPostHistory]   = useState([]);
  const [realtimeStats, setRealtimeStats] = useState({
    totalAccounts: 0, scheduledPosts: 0,
    publishedLastMonth: 0, engagementRate: 0, chartData: [],
  });

  // ── Scheduled posts (API)
  const getScheduledPosts = async () => {
    const token = localStorage.getItem("sm_token");
    if (!token) return [];
    try {
      const res = await fetch("http://127.0.0.1:8000/api/scheduler/my-scheduled", {
        method: "GET",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (data?.needs_index) { console.warn("⚠ Firestore index missing"); return []; }
      if (!res.ok) { console.error("❌ Scheduled posts error:", data); return []; }
      return Array.isArray(data?.posts) ? data.posts : [];
    } catch (error) {
      console.error("Failed to load scheduled posts:", error);
      return [];
    }
  };

  const refreshScheduledPosts = async () => {
    const posts = await getScheduledPosts();
    setScheduledPosts(posts);
  };

  useEffect(() => {
    (async () => { setScheduledPosts(await getScheduledPosts()); })();
  }, []);

  // ── OAuth token from URL + load user profile
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const tokenFromUrl = urlParams.get("token");
    if (tokenFromUrl) {
      localStorage.setItem("sm_token", tokenFromUrl);
      window.history.replaceState({}, "", "/settings");
    }
    const token = tokenFromUrl || localStorage.getItem("sm_token");
    if (!token) {
      setAuthChecked(true);
      return;
    }

    async function loadUser() {
      try {
        const res = await fetch("http://localhost:8000/api/auth/me", {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) {
          // Token invalid/expired → logout
          localStorage.removeItem("sm_token");
          localStorage.removeItem("sm_uid");
          setMode("landing");
          setAuthChecked(true);
          return;
        }
        const data = await res.json();
        if (data?.uid) localStorage.setItem("sm_uid", data.uid);
        else if (data?.user_id) localStorage.setItem("sm_uid", data.user_id);
        setUserProfile((prev) => ({
          ...prev,
          name: data.name || prev.name,
          email: data.email || prev.email,
          phone: data.phone || prev.phone,
          dateOfBirth: data.date_of_birth || prev.dateOfBirth,
          profilePicUrl: data.photo_url || prev.profilePicUrl,
        }));
        setMode("app");
        // OAuth redirect থেকে এলে settings-এ, নইলে dashboard-এ
        if (tokenFromUrl) setNav("settings");
      } catch (err) {
        console.error("User load failed:", err);
        setMode("landing");
      } finally {
        setAuthChecked(true);
      }
    }
    loadUser();
  }, []);

  // ── Realtime: scheduled + published count via Firestore
  useEffect(() => {
    const uid = localStorage.getItem("sm_uid");
    if (!uid) return;
    const postsRef = collection(db, "posts");
    const q1 = query(postsRef, where("user_id", "==", uid), where("status", "in", ["scheduled", "published"]), orderBy("created_at", "desc"));
    const unsub = onSnapshot(q1, (snap) => {
      let scheduled = 0; let published = 0;
      const now = new Date(); const monthAgo = new Date(); monthAgo.setDate(now.getDate() - 30);
      snap.docs.forEach((d) => {
        const x = d.data();
        if (x.status === "scheduled") { scheduled++; return; }
        if (x.status === "published") {
          const publishedAt = x.published_at?.toDate?.() || x.created_at?.toDate?.() || null;
          if (publishedAt && publishedAt >= monthAgo) published++;
        }
      });
      setRealtimeStats((prev) => ({ ...prev, scheduledPosts: scheduled, publishedLastMonth: published, totalAccounts: prev.totalAccounts || 1 }));
    }, (err) => console.error("Realtime posts error:", err));
    return () => unsub();
  }, []);

  // ── Realtime: post history
  useEffect(() => {
    const uid = localStorage.getItem("sm_uid");
    if (!uid) return;
    const postsRef = collection(db, "posts");
    const q = query(postsRef, where("user_id", "==", uid), orderBy("created_at", "desc"));
    const unsub = onSnapshot(q, (snap) => {
      setPostHistory(snap.docs.map((d) => ({ id: d.id, ...d.data() })).slice(0, 50));
    }, (err) => console.error("Realtime post history error:", err));
    return () => unsub();
  }, []);

  // ── Load connected accounts count
  useEffect(() => {
    const token = localStorage.getItem("sm_token");
    if (!token) return;
    async function loadAccounts() {
      try {
        const res = await fetch("http://localhost:8000/api/auth/me", { headers: { Authorization: `Bearer ${token}` } });
        if (!res.ok) return;
        const data = await res.json();
        let count = 0;
        if (data.facebook_page_id) count++;
        if (data.twitter_access_token) count++;
        if (data.linkedin_access_token) count++;
        if (data.instagram_access_token) count++;
        setRealtimeStats((prev) => ({ ...prev, totalAccounts: count }));
      } catch (e) { console.error("Account count failed", e); }
    }
    loadAccounts();
  }, []);

  // ── Auth callbacks
  const mockAuthSuccess = (name, email, profileData) => {
    setUserProfile({
      name: profileData?.name || name,
      email: profileData?.email || email,
      phone: profileData?.phone || "",
      dateOfBirth: profileData?.dateOfBirth || "",
      profilePicUrl: profileData?.profilePicUrl || "",
    });
    setMode("app");
    setNav("dashboard");
  };

  const setAppMode = (newMode, newAuthType = "login") => {
    setMode(newMode);
    setInitialAuthType(newAuthType);
  };

  const handleLogout = () => {
    setMode("landing"); setNav("dashboard");
    localStorage.removeItem("sm_token");
    localStorage.removeItem("sm_uid");
  };

  // ── Sidebar items
  const sidebarItems = [
    { name: "Dashboard",        icon: LayoutDashboard, key: "dashboard" },
    { name: "Create Post",      icon: Edit3,           key: "creator" },
    { name: "Scheduler",        icon: Calendar,        key: "calendar" },
    { name: "Profile",          icon: User,            key: "profile" },
    { name: "Settings & Accounts", icon: Settings,     key: "settings" },
  ];

  const renderAppContent = () => {
    switch (nav) {
      case "dashboard": return <Dashboard realtimeStats={realtimeStats} scheduledPosts={scheduledPosts} postHistory={postHistory} />;
      case "creator":   return <PostCreator setNav={setNav} refreshScheduledPosts={refreshScheduledPosts} />;
      case "calendar":  return <CalendarView scheduledPosts={scheduledPosts} postHistory={postHistory} refreshScheduledPosts={refreshScheduledPosts} />;
      case "profile":   return <ProfileView userProfile={userProfile} setUserProfile={setUserProfile} />;
      case "settings":  return <SettingsView />;
      default:          return <Dashboard realtimeStats={realtimeStats} />;
    }
  };

  // ── Render
  // Auth check চলাকালীন loading দেখাও (token থাকলে /me verify হওয়া পর্যন্ত)
  if (!authChecked) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-50">
        <div className="text-center">
          <div className="text-5xl mb-4 animate-spin">⚙️</div>
          <p className="text-gray-500 font-medium">Loading SocialMaster...</p>
        </div>
      </div>
    );
  }

  if (mode === "landing") return <LandingPage setMode={setAppMode} />;
  if (mode === "auth")    return <AuthView setMode={setAppMode} mockAuth={mockAuthSuccess} initialAuthType={initialAuthType} />;

  // MAIN APP LAYOUT
  return (
    <div className="flex h-screen bg-gray-50 font-sans antialiased">

      {/* ── Desktop Sidebar ── */}
      <div className="hidden lg:flex w-64 flex-col fixed inset-y-0 z-30 bg-white border-r border-gray-200 shadow-xl">
        <div className="flex items-center justify-center h-20 border-b border-gray-200">
          <h1 className="text-2xl font-black text-indigo-600 tracking-wider">
            Social<span className="text-gray-800">Master</span>
          </h1>
        </div>
        <div className="flex flex-col items-center p-4 border-b border-gray-100">
          <div className="w-12 h-12 rounded-full border-2 border-indigo-400 bg-gray-200 shadow-md overflow-hidden">
            {userProfile.profilePicUrl ? (
              <img src={userProfile.profilePicUrl} alt="Profile" className="w-full h-full object-cover" />
            ) : (
              <User className="w-10 h-10 text-gray-500 m-1" />
            )}
          </div>
          <p className="text-sm font-medium mt-2 text-gray-800 truncate">{userProfile.name}</p>
          <p className="text-xs text-indigo-500 font-light truncate">{userProfile.email}</p>
        </div>
        <nav className="flex flex-col flex-grow p-4 space-y-2 overflow-y-auto">
          {sidebarItems.map((item) => (
            <button
              key={item.key} onClick={() => setNav(item.key)}
              className={`flex items-center px-4 py-3 rounded-xl transition duration-200 ${
                nav === item.key
                  ? "bg-indigo-600 text-white shadow-lg shadow-indigo-100 font-bold"
                  : "text-gray-700 hover:bg-gray-100 hover:text-indigo-600 font-medium"
              }`}
            >
              <item.icon className="w-5 h-5 mr-3" />
              {item.name}
            </button>
          ))}
        </nav>
        <div className="p-4 border-t border-gray-200">
          <button
            onClick={handleLogout}
            className="w-full flex items-center px-4 py-3 rounded-xl text-gray-600 hover:bg-red-50 hover:text-red-600 transition duration-200 font-medium"
          >
            <LogOut className="w-5 h-5 mr-3" /> Sign Out
          </button>
        </div>
      </div>

      {/* ── Mobile Sidebar Overlay ── */}
      <div
        className={`fixed inset-0 z-40 lg:hidden transition-opacity ${
          isSidebarOpen ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
        }`}
        onClick={() => setIsSidebarOpen(false)}
      >
        {isSidebarOpen && <div className="absolute inset-0 bg-gray-600 opacity-75" />}
      </div>

      {/* ── Mobile Sidebar Drawer ── */}
      <div
        className={`fixed inset-y-0 left-0 w-64 z-50 bg-white shadow-2xl transform transition duration-300 ease-in-out ${
          isSidebarOpen ? "translate-x-0" : "-translate-x-full"
        } lg:hidden`}
      >
        <div className="flex items-center justify-between h-20 border-b p-4">
          <h1 className="text-xl font-black text-indigo-600 tracking-wider">Social<span className="text-gray-800">Master</span></h1>
          <button onClick={() => setIsSidebarOpen(false)} className="text-gray-500 hover:text-gray-900">
            <XCircle className="w-6 h-6" />
          </button>
        </div>
        <nav className="flex flex-col flex-grow p-4 space-y-2">
          {sidebarItems.map((item) => (
            <button
              key={item.key}
              onClick={() => { setNav(item.key); setIsSidebarOpen(false); }}
              className={`flex items-center px-4 py-3 rounded-xl transition duration-200 ${
                nav === item.key
                  ? "bg-indigo-600 text-white shadow-lg font-bold"
                  : "text-gray-700 hover:bg-gray-100 hover:text-indigo-600 font-medium"
              }`}
            >
              <item.icon className="w-5 h-5 mr-3" />
              {item.name}
            </button>
          ))}
          <div className="pt-4">
            <button
              onClick={handleLogout}
              className="w-full flex items-center px-4 py-3 rounded-xl text-gray-600 hover:bg-red-50 hover:text-red-600 transition duration-200 font-medium"
            >
              <LogOut className="w-5 h-5 mr-3" /> Sign Out
            </button>
          </div>
        </nav>
      </div>

      {/* ── Main Content ── */}
      <div className="flex-1 flex flex-col lg:ml-64 overflow-y-auto">
        {/* Mobile Top Bar */}
        <header className="sticky top-0 z-20 lg:hidden bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
            <button onClick={() => setIsSidebarOpen(true)} className="text-gray-500 hover:text-gray-900">
              <Menu className="w-6 h-6" />
            </button>
            <h1 className="text-xl font-black text-indigo-600">Social<span className="text-gray-800">Master</span></h1>
            <div className="w-8 h-8 rounded-full bg-gray-200 border border-indigo-400 overflow-hidden">
              {userProfile.profilePicUrl ? (
                <img src={userProfile.profilePicUrl} alt="Profile" className="w-full h-full object-cover" />
              ) : (
                <User className="w-6 h-6 text-gray-500 m-1" />
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 pb-10">{renderAppContent()}</main>
      </div>
    </div>
  );
};

export default App;
