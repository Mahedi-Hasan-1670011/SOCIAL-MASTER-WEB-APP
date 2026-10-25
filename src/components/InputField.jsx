// --- InputField Helper Component ---
const InputField = ({
  label,
  id,
  type = "text",
  value,
  onChange,
  placeholder,
  disabled = false,
}) => (
  <div className="flex flex-col space-y-1">
    <label htmlFor={id} className="text-sm font-medium text-gray-600">
      {label}
    </label>
    <input
      id={id}
      type={type}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      disabled={disabled}
      className={`w-full rounded-lg border border-gray-300 px-4 py-2 text-gray-800 shadow-sm transition-shadow focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 ${
        disabled ? "bg-gray-100 cursor-not-allowed" : "bg-white"
      }`}
    />
  </div>
 );