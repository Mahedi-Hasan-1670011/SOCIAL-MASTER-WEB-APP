// src/pages/AuthView.jsx
import React, { useState } from "react";
import { loginWithEmail, signupWithEmail } from "../firebaseAuth";

const API_BASE = "http://127.0.0.1:8000";

async function backendFirebaseLogin({ user_id, email, name, photo_url }) {
  const res = await fetch(`${API_BASE}/api/auth/firebase-login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id, email, name, photo_url }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Backend login failed");
  if (data.token) {
    localStorage.setItem("sm_token", data.token);
    localStorage.setItem("sm_uid", user_id);
  }
  return data;
}

const AuthView = ({ setMode, mockAuth, initialAuthType = "login" }) => {
  const [authType, setAuthType] = useState(initialAuthType);
  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [name, setName]         = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (authType === "login") {
      try {
        const { user, profile } = await loginWithEmail({ email, password });
        alert("Login successful!");
        await backendFirebaseLogin({
          user_id: user.uid || `uid-${email}`,
          email: user.email || email,
          name: profile?.name || user.displayName || name || "User",
          photo_url: profile?.profilePicUrl || user.photoURL || null,
        });
        mockAuth(profile?.name || user.displayName || "User", user.email, profile);
      } catch (error) {
        alert("❌ Login Failed: " + error.message);
        console.error(error);
      }
    } else {
      try {
        await signupWithEmail({ name, email, password });
        alert("Account created! Please sign in.");
        setAuthType("login");
      } catch (error) {
        alert("❌ Signup Failed: " + error.message);
        console.error(error);
      }
    }
  };

  const isLogin = authType === "login";

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <div className="max-w-md w-full space-y-6 bg-white p-10 rounded-xl shadow-2xl border border-gray-200">
        <h2 className="text-center text-3xl font-extrabold text-gray-900">
          {isLogin ? "Sign In to Your Account" : "Create an Account"}
        </h2>

        <form className="space-y-6" onSubmit={handleSubmit}>
          {!isLogin && (
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-gray-700">Full Name</label>
              <input
                id="name" type="text" value={name}
                onChange={(e) => setName(e.target.value)} required={!isLogin}
                className="mt-1 block w-full p-3 border border-gray-300 rounded-lg shadow-sm focus:ring-indigo-500 focus:border-indigo-500"
              />
            </div>
          )}
          <div>
            <label htmlFor="email" className="block text-sm font-medium text-gray-700">Email Address</label>
            <input
              id="email" type="email" value={email}
              onChange={(e) => setEmail(e.target.value)} required
              className="mt-1 block w-full p-3 border border-gray-300 rounded-lg shadow-sm focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>
          <div>
            <label htmlFor="password" className="block text-sm font-medium text-gray-700">Password</label>
            <input
              id="password" type="password" value={password}
              onChange={(e) => setPassword(e.target.value)} required
              className="mt-1 block w-full p-3 border border-gray-300 rounded-lg shadow-sm focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>
          <button
            type="submit"
            className="w-full flex justify-center py-3 px-4 border border-transparent rounded-lg shadow-sm text-lg font-medium text-white bg-indigo-600 hover:bg-indigo-700 transition duration-300"
          >
            {isLogin ? "Sign In" : "Register"}
          </button>
        </form>

        <div className="text-center">
          <button
            onClick={() => setAuthType(isLogin ? "register" : "login")}
            className="text-sm font-medium text-indigo-600 hover:text-indigo-500"
          >
            {isLogin ? "Don't have an account? Sign Up" : "Already have an account? Sign In"}
          </button>
          <button
            onClick={() => setMode("landing")}
            className="mt-2 block w-full text-xs text-gray-500 hover:text-gray-700"
          >
            Back to Landing Page
          </button>
        </div>
      </div>
    </div>
  );
};

export default AuthView;
