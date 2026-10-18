import { auth, db } from "./firebaseconfig";

import {
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  updateProfile,
  signOut,
} from "firebase/auth";

import {
  doc,
  setDoc,
  getDoc,
  serverTimestamp,
  updateDoc,
} from "firebase/firestore";

const API_BASE = "http://127.0.0.1:8000";


// --------------------------------------
// 🔥 BACKEND LOGIN FOR JWT
// --------------------------------------
async function backendFirebaseLogin({ user_id, email, name, photo_url }) {
  const res = await fetch(`${API_BASE}/api/auth/firebase-login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id,
      email,
      name,
      photo_url,
    }),
  });

  const data = await res.json();

  if (!res.ok) throw new Error(data.detail || "Backend login failed");

  // Save JWT token
  if (data.token) {
    localStorage.setItem("sm_token", data.token);
  }

  console.log("🔥 Backend JWT Login Success:", data);
  return data;
}

// --------------------------------------
// 🔥 SIGNUP
// --------------------------------------
export async function signupWithEmail({ name, email, password }) {
  const cred = await createUserWithEmailAndPassword(auth, email, password);

  await updateProfile(cred.user, { displayName: name });

  await setDoc(doc(db, "users", cred.user.uid), {
    name,
    email,
    phone: "",
    dateOfBirth: "",
    profilePicUrl: "",
    createdAt: serverTimestamp(),
  });

  return cred.user;
}

// --------------------------------------
// 🔥 LOGIN (Firebase + Backend JWT)
// --------------------------------------
export async function loginWithEmail({ email, password }) {
  const cred = await signInWithEmailAndPassword(auth, email, password);
  const user = cred.user;

  const snap = await getDoc(doc(db, "users", user.uid));
  const profileData = snap.exists() ? snap.data() : {};

  // Backend JWT login
  await backendFirebaseLogin({
    user_id: user.uid,
    email: user.email,
    name: profileData.name || user.displayName || "User",
    photo_url: profileData.profilePicUrl || user.photoURL || "",
  });

  return { user, profile: profileData };
}

// --------------------------------------
// 🔥 UPDATE PROFILE
// --------------------------------------
export async function updateUserProfile(updates) {
  if (!auth.currentUser) throw new Error("User not logged in");

  const uid = auth.currentUser.uid;
  const userRef = doc(db, "users", uid);

  await updateDoc(userRef, {
    ...updates,
    updatedAt: serverTimestamp(),
  });

  return true;
}

// --------------------------------------
// 🔥 LOGOUT
// --------------------------------------
export function logout() {
  localStorage.removeItem("sm_token");
  return signOut(auth);
}

export async function getUserProfile(uid) {
    const ref = doc(db, "users", uid);
    const snap = await getDoc(ref);
    if (snap.exists()) return snap.data();
    return null;
}

export { backendFirebaseLogin };
