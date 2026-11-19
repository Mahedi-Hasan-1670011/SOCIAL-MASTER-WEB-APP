
// 7. Main Application Component
const App = () => {
    // top-level state: 'landing', 'auth', 'app'
    const [mode, setMode] = useState('landing');
    // sub-level state for app navigation
    const [nav, setNav] = useState('dashboard');
    const [isSidebarOpen, setIsSidebarOpen] = useState(false);
    const [userProfile, setUserProfile] = useState({
        name: 'Guest User',
        email: 'guest@socialmaster.com',
        profilePicUrl: null, // Base64 or URL
        phone: '555-010-0000',
        dateOfBirth: '1990-01-01',
    });

    const mockAuthSuccess = (name, email) => {
        setUserProfile(prev => ({
            ...prev,
            name: name,
            email: email,
        }));
        setMode('app');
        setNav('dashboard');
    };

    const setAppMode = (newMode, newAuthType = 'login') => {
        if (newMode === 'auth') {
             // Reset login/register fields when entering auth mode
             setMode('auth');
        } else {
             setMode(newMode);
        }
    };

    const handleLogout = () => {
        setMode('landing');
        setNav('dashboard'); // Reset main app nav
    }

    const sidebarItems = [
        { name: 'Dashboard', icon: LayoutDashboard, key: 'dashboard' },
        { name: 'Create Post', icon: Edit3, key: 'creator' },
        { name: 'Scheduler', icon: Calendar, key: 'calendar' },
        { name: 'Profile', icon: User, key: 'profile' }, // New Profile link
        { name: 'Settings & Accounts', icon: Settings, key: 'settings' },
    ];

    const renderAppContent = () => {
        switch (nav) {
            case 'dashboard':
                return <Dashboard />;
            case 'creator':
                return <PostCreator setNav={setNav} />;
            case 'calendar':
                return <CalendarView />;
            case 'profile':
                return <ProfileView userProfile={userProfile} setUserProfile={setUserProfile} />;
            case 'settings':
                return <SettingsView />;
            default:
                return <Dashboard />;
        }
    };

    if (mode === 'landing') {
        return <LandingPage setMode={setAppMode} />;
    }

    if (mode === 'auth') {
        return <AuthView setMode={setAppMode} mockAuth={mockAuthSuccess} />;
    }

    // Main App Mode
    return (
        <div className="flex h-screen bg-gray-50 font-sans antialiased">
            {/* Sidebar (Desktop) */}
            <div className="hidden lg:flex w-64 flex-col fixed inset-y-0 z-30 bg-white border-r border-gray-200 shadow-xl">
                <div className="flex items-center justify-center h-20 border-b border-gray-200">
                    <h1 className="text-2xl font-black text-indigo-600 tracking-wider">
                        Social<span className="text-gray-800">Master</span>
                    </h1>
                </div>
                <div className="flex flex-col items-center p-4 border-b border-gray-100">
                    <div className="w-12 h-12 rounded-full border-2 border-indigo-400 bg-gray-200 shadow-md overflow-hidden">
                        {userProfile.profilePicUrl ? (
                            <img src={userProfile.profilePicUrl} alt="Profile" className="w-full h-full object-cover" />
                        ) : (
                            <User className="w-10 h-10 text-gray-500 m-1" />
                        )}
                    </div>
                    <p className="text-sm font-medium mt-2 text-gray-800 truncate">{userProfile.name}</p>
                    <p className="text-xs text-indigo-500 font-light truncate">{userProfile.email}</p>
                </div>

                <nav className="flex flex-col flex-grow p-4 space-y-2 overflow-y-auto">
                    {sidebarItems.map(item => (
                        <button
                            key={item.key}
                            onClick={() => setNav(item.key)}
                            className={`flex items-center px-4 py-3 rounded-xl transition duration-200 ${
                                nav === item.key
                                    ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-100 font-bold'
                                    : 'text-gray-700 hover:bg-gray-100 hover:text-indigo-600 font-medium'
                            }`}
                        >
                            <item.icon className="w-5 h-5 mr-3" />
                            {item.name}
                        </button>
                    ))}
                </nav>
                <div className="p-4 border-t border-gray-200">
                     <button
                        onClick={handleLogout}
                        className="w-full flex items-center px-4 py-3 rounded-xl text-gray-600 hover:bg-red-50 hover:text-red-600 transition duration-200 font-medium"
                    >
                        <LogOut className="w-5 h-5 mr-3" />
                        Sign Out
                    </button>
                </div>
            </div>

            {/* Mobile Sidebar Toggle */}
            <div
                className={`fixed inset-0 z-40 lg:hidden transition-opacity ${
                    isSidebarOpen ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none'
                }`}
                onClick={() => setIsSidebarOpen(false)}
            >
                {isSidebarOpen && <div className="absolute inset-0 bg-gray-600 opacity-75"></div>}
            </div>
            <div
                className={`fixed inset-y-0 left-0 w-64 z-50 bg-white shadow-2xl transform transition duration-300 ease-in-out ${
                    isSidebarOpen ? 'translate-x-0' : '-translate-x-full'
                } lg:hidden`}
            >
                 <div className="flex items-center justify-between h-20 border-b p-4">
                    <h1 className="text-xl font-black text-indigo-600 tracking-wider">
                        Social<span className="text-gray-800">Master</span>
                    </h1>
                    <button onClick={() => setIsSidebarOpen(false)} className="text-gray-500 hover:text-gray-900">
                        <XCircle className="w-6 h-6" />
                    </button>
                </div>
                 <nav className="flex flex-col flex-grow p-4 space-y-2">
                    {sidebarItems.map(item => (
                        <button
                            key={item.key}
                            onClick={() => { setNav(item.key); setIsSidebarOpen(false); }}
                            className={`flex items-center px-4 py-3 rounded-xl transition duration-200 ${
                                nav === item.key
                                    ? 'bg-indigo-600 text-white shadow-lg font-bold'
                                    : 'text-gray-700 hover:bg-gray-100 hover:text-indigo-600 font-medium'
                            }`}
                        >
                            <item.icon className="w-5 h-5 mr-3" />
                            {item.name}
                        </button>
                    ))}
                    <div className="pt-4">
                         <button
                            onClick={handleLogout}
                            className="w-full flex items-center px-4 py-3 rounded-xl text-gray-600 hover:bg-red-50 hover:text-red-600 transition duration-200 font-medium"
                        >
                            <LogOut className="w-5 h-5 mr-3" />
                            Sign Out
                        </button>
                    </div>
                </nav>
            </div>


            {/* Main Content Area */}
            <div className="flex-1 flex flex-col lg:ml-64 overflow-y-auto">
                {/* Top Bar for Mobile */}
                <header className="sticky top-0 z-20 lg:hidden bg-white shadow-sm border-b border-gray-200">
                    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
                        <button onClick={() => setIsSidebarOpen(true)} className="text-gray-500 hover:text-gray-900">
                            <Menu className="w-6 h-6" />
                        </button>
                        <h1 className="text-xl font-black text-indigo-600">Social<span className="text-gray-800">Master</span></h1>
                        <div className="w-8 h-8 rounded-full bg-gray-200 border border-indigo-400 overflow-hidden">
                            {userProfile.profilePicUrl ? (
                                <img src={userProfile.profilePicUrl} alt="Profile" className="w-full h-full object-cover" />
                            ) : (
                                <User className="w-6 h-6 text-gray-500 m-1" />
                            )}
                        </div>
                    </div>
                </header>

                <main className="flex-1 pb-10">
                    {renderAppContent()}
                </main>
            </div>
        </div>
    );
};