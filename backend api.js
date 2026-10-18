export async function signupUser(userData) {
  try {
    const response = await fetch("http://127.0.0.1:8000/users/signup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(userData),
    });

    if (!response.ok) {
      throw new Error("Server Error");
    }

    const data = await response.json();
    alert("User created successfully!");
    return data;
  } catch (error) {
    alert("Error connecting to backend!");
    console.error(error);
    return { error: error.message };
  }
}
export async function loginUser(userData) {
  try {
    const response = await fetch("http://127.0.0.1:8000/users/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(userData),
    });

    const data = await response.json();

    if (!response.ok) {
      alert(`Login failed: ${data.detail}`);
      return;
    }

    alert("Login successful!");
    console.log("Token:", data.token);
    return data;

  } catch (error) {
    alert("Error connecting to backend!");
    console.error(error);
  }
}

