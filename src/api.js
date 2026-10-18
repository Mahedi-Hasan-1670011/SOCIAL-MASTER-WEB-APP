// src/api.js

const API_BASE = "http://127.0.0.1:8000";

// UNIVERSAL API REQUEST WITH JWT
export async function apiRequest(path, options = {}) {
  const token = localStorage.getItem("sm_token");

  const headers = {
    "Content-Type": "application/json",
    Authorization: token ? `Bearer ${token}` : "",
    ...options.headers,
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  return res;
}

// Backend থেকে ডাটা ফেচ করার হেল্পার
export async function apiGet(path) {
  const token = localStorage.getItem("sm_token");

  const res = await fetch(`http://127.0.0.1:8000${path}`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
      Authorization: token ? `Bearer ${token}` : "",
    },
  });

  return res.json();
}

export async function createPost(data) {
  const token = localStorage.getItem("sm_token");

  const formData = new FormData();
  formData.append("content", data.content);
  formData.append("platforms", data.platforms);

  if (data.schedule_date) formData.append("schedule_date", data.schedule_date);
  if (data.schedule_time) formData.append("schedule_time", data.schedule_time);
  if (data.media) formData.append("media", data.media);

  const res = await fetch("http://127.0.0.1:8000/api/posts/create", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`
    },
    body: formData
  });

  return await res.json();
}

