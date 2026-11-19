import { useState } from "react";

export default function PostForm() {
  const [content, setContent] = useState("");
  const [media, setMedia] = useState(null);
  const [message, setMessage] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();

    const token = localStorage.getItem("sm_token"); // JWT token

    if (!token) {
      setMessage("Please log in first!");
      return;
    }

    const formData = new FormData();
    formData.append("content", content);
    formData.append("platforms", "facebook");
    if (media) formData.append("media", media);

    try {
      const res = await fetch("http://127.0.0.1:8000/api/social-post/publish", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`, // important!
        },
        body: formData,
      });

      const data = await res.json();
      setMessage(JSON.stringify(data, null, 2));
    } catch (err) {
      setMessage("Error: " + err.message);
    }
  };

  return (
    <div className="p-4 bg-gray-800 text-white rounded-lg max-w-md mx-auto">
      <h2 className="text-xl mb-3">Create Facebook Post</h2>

      <form onSubmit={handleSubmit} className="space-y-3">
        <textarea
          className="w-full p-2 rounded text-black"
          placeholder="Write something..."
          onChange={(e) => setContent(e.target.value)}
        />

        <input
          type="file"
          accept="image/*"
          onChange={(e) => setMedia(e.target.files[0])}
        />

        <button
          className="bg-blue-600 px-4 py-2 rounded w-full"
          type="submit"
        >
          Publish to Facebook
        </button>
      </form>

      {message && (
        <pre className="bg-black p-2 mt-4 rounded text-green-400 text-sm">
          {message}
        </pre>
      )}
    </div>
  );
}
