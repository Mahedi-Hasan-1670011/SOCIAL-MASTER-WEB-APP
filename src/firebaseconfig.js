import { getAuth } from "firebase/auth";
import { getFirestore } from "firebase/firestore";
import { initializeApp } from "firebase/app";
import { getAnalytics } from "firebase/analytics";

const firebaseconfig = {
  apiKey: "AIzaSyCMNfTNw8FNwkv8fCYlVxF1ye8mB74NwOQ",
  authDomain: "social-master-d1c63.firebaseapp.com",
  projectId: "social-master-d1c63",
  //storageBucket: "social-master-d1c63.firebasestorage.app",
  storageBucket: "social-master-d1c63.appspot.com",

  messagingSenderId: "980047259625",
  appId: "1:980047259625:web:ff270f0cbcbacdd51d4d78",
  measurementId: "G-ZPXR3PZS9L"
};

// ✅ Initialize Firebase
const app = initializeApp(firebaseconfig);
const auth = getAuth(app);
window.auth = auth; 
const db = getFirestore(app);
const analytics = getAnalytics(app);

export { app, auth, db, analytics };
