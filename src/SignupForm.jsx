import { useState } from "react";
import { createUserWithEmailAndPassword } from "firebase/auth";
import { doc, setDoc } from "firebase/firestore";
import { auth, db } from "./firebaseconfig";

export default function SignupForm() {
  const [form, setForm] = useState({ name: "", email: "", password: "" });

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    try {
      const userCredential = await createUserWithEmailAndPassword(
        auth,
        form.email,
        form.password
      );

      const user = userCredential.user;
      console.log("✅ User created:", user.uid);

      // ✅ Firestore write
      await setDoc(doc(db, "users", user.uid), {
        name: form.name,
        email: form.email,
        createdAt: new Date(),
      });

      alert("✅ Account created and saved in Firestore!");
    } catch (error) {
      console.error("❌ Error saving to Firestore:", error);
      alert("Error: " + error.message);
    }
  };

  return (
    <div className="p-6 max-w-sm mx-auto bg-gray-800 rounded-2xl shadow-md text-white">
      <h2 className="text-xl font-semibold">Create an Account</h2>
      <form onSubmit={handleSubmit} className="space-y-3">
        <input
          name="name"
          type="text"
          placeholder="Full Name"
          value={form.name}
          onChange={handleChange}
          className="w-full p-2 rounded bg-gray-700 border border-gray-600"
          required
        />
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
          className="w-full bg-indigo-700 hover:bg-indigo-800 py-2 rounded font-medium"
        >
          Register
        </button>
      </form>
    </div>
  );
}
