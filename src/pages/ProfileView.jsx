// src/pages/ProfileView.jsx
import React, { useState, useEffect, useRef } from "react";
import { User, Camera, Cake, Save } from "../components/icons";
import { db } from "../firebaseConfig";
import { doc, updateDoc, serverTimestamp } from "firebase/firestore";

const API_BASE = "http://127.0.0.1:8000";

// ── Helper: small reusable input
const InputField = ({ label, id, type = "text", value, onChange, placeholder, disabled = false }) => (
  <div className="flex flex-col space-y-1">
    <label htmlFor={id} className="text-sm font-medium text-gray-600">{label}</label>
    <input
      id={id} type={type} value={value} onChange={onChange}
      placeholder={placeholder} disabled={disabled}
      className={`w-full rounded-lg border border-gray-300 px-4 py-2 text-gray-800 shadow-sm transition focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 focus:outline-none ${
        disabled ? "bg-gray-100 cursor-not-allowed" : "bg-white"
      }`}
    />
  </div>
);

// ── Calculate age from dob string
const getAge = (dobString) => {
  if (!dobString) return null;
  const today = new Date();
  const birth = new Date(dobString);
  if (isNaN(birth.getTime())) return null;
  let age = today.getFullYear() - birth.getFullYear();
  const m = today.getMonth() - birth.getMonth();
  if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
  return age < 0 ? null : age;
};

// ── Convert image file → base64 (for Firestore storage)
const fileToBase64 = (file) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });

// ─────────────────────────────────────────────────────────────
const ProfileView = ({ userProfile, setUserProfile }) => {
  const [name, setName]               = useState(userProfile.name || "");
  const [email]                       = useState(userProfile.email || "");
  const [phone, setPhone]             = useState(userProfile.phone || "");
  const [dateOfBirth, setDateOfBirth] = useState(userProfile.dateOfBirth || "");
  const [profilePic, setProfilePic]   = useState(userProfile.profilePicUrl || "");
  const [picFile, setPicFile]         = useState(null);
  const [picPreview, setPicPreview]   = useState(userProfile.profilePicUrl || "");
  const [saving, setSaving]           = useState(false);
  const [loadingProfile, setLoadingProfile] = useState(false);
  const [successMsg, setSuccessMsg]   = useState("");
  const [errorMsg, setErrorMsg]       = useState("");
  const fileInputRef = useRef(null);

  // ── Sync when parent userProfile changes
  useEffect(() => {
    setName(userProfile.name || "");
    setPhone(userProfile.phone || "");
    setDateOfBirth(userProfile.dateOfBirth || "");
    setProfilePic(userProfile.profilePicUrl || "");
    setPicPreview(userProfile.profilePicUrl || "");
  }, [userProfile]);

  // ── Load fresh profile from backend on mount
  useEffect(() => {
    const token = localStorage.getItem("sm_token");
    if (!token) return;
    setLoadingProfile(true);
    fetch(`${API_BASE}/api/auth/user/profile`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then((data) => {
        if (data.uid) {
          setName(data.name || "");
          setPhone(data.phone || "");
          setDateOfBirth(data.dateOfBirth || "");
          setProfilePic(data.profilePicUrl || "");
          setPicPreview(data.profilePicUrl || "");
          setUserProfile((prev) => ({
            ...prev,
            name: data.name || prev.name,
            phone: data.phone || prev.phone,
            dateOfBirth: data.dateOfBirth || prev.dateOfBirth,
            profilePicUrl: data.profilePicUrl || prev.profilePicUrl,
          }));
        }
      })
      .catch((e) => console.warn("Profile load failed:", e))
      .finally(() => setLoadingProfile(false));
  }, []);

  // ── Handle image file select → preview
  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
      setErrorMsg("Image size must be under 2MB.");
      return;
    }
    setPicFile(file);
    const preview = URL.createObjectURL(file);
    setPicPreview(preview);
    setErrorMsg("");
  };

  // ── Save profile
  const handleUpdateProfile = async (e) => {
    e.preventDefault();
    setSuccessMsg("");
    setErrorMsg("");

    if (!name.trim()) { setErrorMsg("Name cannot be empty."); return; }

    setSaving(true);
    try {
      const token = localStorage.getItem("sm_token");
      const uid   = localStorage.getItem("sm_uid");

      // 1) Upload photo → convert to base64 and save to Firestore
      let finalPicUrl = profilePic;
      if (picFile) {
        const base64 = await fileToBase64(picFile);
        finalPicUrl = base64;
      }

      // 2) Save to Firestore directly (name, phone, dob, photo)
      if (uid) {
        await updateDoc(doc(db, "users", uid), {
          name,
          phone,
          dateOfBirth,
          profilePicUrl: finalPicUrl,
          photo_url:     finalPicUrl,
          updatedAt: serverTimestamp(),
        });
      }

      // 3) Also sync to backend via PUT /api/auth/user/profile
      if (token) {
        await fetch(`${API_BASE}/api/auth/user/profile`, {
          method: "PUT",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            name,
            phone,
            dateOfBirth,
            profilePicUrl: finalPicUrl,
          }),
        });
      }

      // 4) Update local state
      setProfilePic(finalPicUrl);
      setPicPreview(finalPicUrl);
      setPicFile(null);
      setUserProfile((prev) => ({
        ...prev,
        name,
        phone,
        dateOfBirth,
        profilePicUrl: finalPicUrl,
      }));

      setSuccessMsg("✅ Profile saved successfully!");
      setTimeout(() => setSuccessMsg(""), 3000);
    } catch (err) {
      console.error(err);
      setErrorMsg("❌ Save failed: " + err.message);
    } finally {
      setSaving(false);
    }
  };

  const age = getAge(dateOfBirth);

  return (
    <div className="space-y-8 p-4 md:p-8">
      <h1 className="text-3xl font-extrabold text-gray-900">User Profile</h1>

      {loadingProfile && (
        <div className="flex items-center gap-2 text-sm text-indigo-600 animate-pulse">
          <span>⏳ Loading profile data...</span>
        </div>
      )}

      <div className="max-w-2xl mx-auto space-y-6">

        {/* ── Avatar Card ── */}
        <div className="bg-white rounded-xl shadow-lg border border-gray-100 p-6">
          <div className="flex flex-col sm:flex-row items-center gap-6">

            {/* Avatar circle */}
            <div className="relative flex-shrink-0">
              <div className="w-28 h-28 rounded-full border-4 border-indigo-200 bg-gray-100 shadow-md overflow-hidden">
                {picPreview ? (
                  <img src={picPreview} alt="Profile" className="w-full h-full object-cover" />
                ) : (
                  <User className="w-16 h-16 text-gray-400 m-6" />
                )}
              </div>
              {/* Camera overlay */}
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="absolute bottom-0 right-0 w-9 h-9 bg-indigo-600 rounded-full flex items-center justify-center shadow-lg hover:bg-indigo-700 transition"
                title="Change photo"
              >
                <Camera className="w-4 h-4 text-white" />
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={handleFileChange}
              />
            </div>

            {/* Info */}
            <div className="text-center sm:text-left">
              <p className="text-xl font-bold text-gray-900">{name || "—"}</p>
              <p className="text-sm text-gray-500">{email}</p>
              {age !== null && (
                <p className="text-sm text-indigo-600 mt-1 flex items-center gap-1">
                  <Cake className="w-4 h-4" /> {age} years old
                </p>
              )}
              {picFile && (
                <p className="mt-2 text-xs text-yellow-600 font-medium">
                  📷 New photo selected — click Save to apply
                </p>
              )}
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="mt-3 text-xs text-indigo-600 underline hover:text-indigo-800"
              >
                Change profile photo
              </button>
            </div>
          </div>
        </div>

        {/* ── Edit Form ── */}
        <div className="bg-white rounded-xl shadow-lg border border-gray-100 p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Edit Profile</h2>

          {/* Success / Error messages */}
          {successMsg && (
            <div className="mb-4 px-4 py-3 bg-green-50 border border-green-200 text-green-700 rounded-lg text-sm font-medium">
              {successMsg}
            </div>
          )}
          {errorMsg && (
            <div className="mb-4 px-4 py-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm font-medium">
              {errorMsg}
            </div>
          )}

          <form onSubmit={handleUpdateProfile} className="space-y-4">
            <InputField
              label="Full Name"
              id="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Enter your full name"
            />

            <InputField
              label="Email Address (cannot change)"
              id="email"
              type="email"
              value={email}
              onChange={() => {}}
              disabled
            />

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <InputField
                label="Date of Birth"
                id="dob"
                type="date"
                value={dateOfBirth}
                onChange={(e) => setDateOfBirth(e.target.value)}
              />
              <div className="flex flex-col space-y-1">
                <label className="text-sm font-medium text-gray-600 flex items-center gap-1">
                  <Cake className="w-4 h-4 text-pink-400" /> Calculated Age
                </label>
                <div className="w-full rounded-lg border border-gray-300 bg-gray-50 px-4 py-2 text-gray-700 text-sm">
                  {age !== null ? `${age} years old` : "—"}
                </div>
              </div>
            </div>

            <InputField
              label="Phone Number"
              id="phone"
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="+880-1234-567890"
            />

            <button
              type="submit"
              disabled={saving}
              className="w-full flex items-center justify-center gap-2 py-3 px-4 rounded-xl text-white font-semibold text-base bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition duration-200 shadow-md"
            >
              {saving ? (
                <>
                  <span className="animate-spin text-lg">⏳</span> Saving...
                </>
              ) : (
                <>
                  <Save className="w-5 h-5" /> Save Changes
                </>
              )}
            </button>
          </form>
        </div>

        {/* ── Account Info Card ── */}
        <div className="bg-indigo-50 rounded-xl border border-indigo-100 p-5">
          <h3 className="text-sm font-semibold text-indigo-700 mb-3">Account Info</h3>
          <div className="grid grid-cols-2 gap-3 text-xs text-gray-600">
            <div>
              <p className="font-medium text-gray-500">User ID</p>
              <p className="font-mono text-gray-700 truncate">{localStorage.getItem("sm_uid") || "—"}</p>
            </div>
            <div>
              <p className="font-medium text-gray-500">Auth Token</p>
              <p className="font-mono text-gray-700 truncate">
                {localStorage.getItem("sm_token")
                  ? `${localStorage.getItem("sm_token").slice(0, 20)}...`
                  : "—"}
              </p>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
};

export default ProfileView;
