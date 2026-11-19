import { useState } from "react";
import { loginWithEmail } from "./firebaseAuth";

// backendFirebaseLogin already inside firebaseAuth.js
import backendFirebaseLogin from "./firebaseAuth"; 

export default function LoginForm({ onSuccess }) {
  const [form, setForm] = useState({ email: "", password: "" });
  const [message, setMessage] = useState("");

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    try {
      // 1️⃣ Firebase Login
      const { user, profile } = await loginWithEmail(form);

      // 2️⃣ Backend JWT Login
      const jwtResult = await backendFirebaseLogin({
        user_id: user.uid,
        email: user.email,
        name: profile?.name || user.displayName || "User",
        photo_url: profile?.profilePicUrl || user.photoURL || null,
      });

      // 3️⃣ Save JWT
      localStorage.setItem("sm_token", jwtResult.token);

      setMessage("Login Successful ✅");

      // 4️⃣ Tell App.jsx → LOGIN DONE
      if (onSuccess) {
        onSuccess(
          profile?.name || user.displayName || "User",
          user.email,
          profile
        );
      }
      
    } catch (err) {
      setMessage("❌ " + err.message);
    }
  };

  return (
    <div className="p-6 max-w-sm mx-auto bg-gray-800 rounded-2xl shadow-md text-white">
      <h2 className="text-xl mb-4 font-semibold">Login</h2>

      <form onSubmit={handleSubmit} className="space-y-3">
        <input
          name="email"
          type="email"
          placeholder="Email"
          value={form.email}
          onChange={handleChange}
          className="w-full p-2 rounded bg-gray-700 border border-gray-600"
          required
        />

        <input
          name="password"
          type="password"
          placeholder="Password"
          value={form.password}
          onChange={handleChange}
          className="w-full p-2 rounded bg-gray-700 border border-gray-600"
          required
        />

        <button
          type="submit"
          className="w-full bg-blue-600 hover:bg-blue-700 py-2 rounded font-semibold"
        >
          Login
        </button>
      </form>

      {message && <p className="mt-4 text-green-400">{message}</p>}
    </div>
  );
}
