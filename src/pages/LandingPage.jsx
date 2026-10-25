// src/pages/LandingPage.jsx
import React from "react";

const LandingPage = ({ setMode }) => (
  <div className="min-h-screen flex flex-col justify-center items-center bg-gray-900 text-white p-4">
    <div className="text-center space-y-8 max-w-3xl">
      <h1 className="text-6xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 to-pink-500 sm:text-7xl">
        Social<span className="text-white">Master</span>
      </h1>
      <p className="text-xl text-indigo-200 font-light">
        Automate your social media strategy, analyze performance, and schedule
        content across all platforms from one powerful dashboard.
      </p>
      <div className="flex flex-col sm:flex-row justify-center space-y-4 sm:space-y-0 sm:space-x-6 pt-4">
        <button
          onClick={() => setMode("auth", "register")}
          className="px-8 py-3 bg-pink-500 text-white font-bold rounded-xl text-lg shadow-2xl shadow-pink-500/50 hover:bg-pink-600 transition duration-300 transform hover:scale-105"
        >
          Start Free Trial
        </button>
        <button
          onClick={() => setMode("auth", "login")}
          className="px-8 py-3 border border-indigo-400 text-indigo-300 font-semibold rounded-xl text-lg hover:bg-indigo-800 transition duration-300"
        >
          Log In
        </button>
      </div>
    </div>
  </div>
);

export default LandingPage;
