
const API_BASE_URL = "http://127.0.0.1:8000/api";

document.addEventListener("DOMContentLoaded", () => {

    function getResults(data) {

        if (Array.isArray(data)) return data;

        if (data && Array.isArray(data.results)) return data.results;

        return [];

    }

    function createElement(tag, className, text) {

        const element = document.createElement(tag);

        if (className) element.className = className;

        if (text !== undefined && text !== null) {

            element.textContent = text;

        }

        return element;

    }

    function showMessage(element, message, type = "info") {

        if (!element) return;

        element.textContent = message;

        element.dataset.type = type;

        element.hidden = !message;

    }

    function getErrorMessage(data, fallback = "Something went wrong.") {

        if (!data) return fallback;

        if (typeof data.detail === "string") {

            return data.detail;

        }

        if (typeof data.message === "string") {

            return data.message;

        }

        if (typeof data === "string") {

            return data;

        }

        if (typeof data === "object") {

            const messages = [];

            Object.entries(data).forEach(([field, value]) => {

                const text = Array.isArray(value)

                    ? value.join(" ")

                    : typeof value === "string"

                        ? value

                        : JSON.stringify(value);

                messages.push(`${field}: ${text}`);

            });

            if (messages.length) return messages.join(" | ");

        }

        return fallback;

    }

    function getServiceModeLabel(mode) {

        const labels = {

            SALON: "Salon / Shop",

            HOME: "Home service",

            BOTH: "Home service and salon visits"

        };

        return labels[mode] || "Booking options not specified";

    }

    function getProfessionalTypeLabel(type) {

        if (!type) return "Beauty professional";

        return type

            .toLowerCase()

            .replace(/\_/g, " ")

            .replace(/\b\w/g, letter => letter.toUpperCase());

    }

    const menuToggle = document.querySelector("#menuToggle");

    const navLinks = document.querySelector("#navLinks");

    if (menuToggle && navLinks) {

        menuToggle.addEventListener("click", () => {

            const isOpen = navLinks.classList.toggle("mp-nav-open");

            menuToggle.setAttribute("aria-expanded", String(isOpen));

            menuToggle.textContent = isOpen ? "\u2715" : "\u2630";

        });

        navLinks.querySelectorAll("a").forEach(link => {

            link.addEventListener("click", () => {

                navLinks.classList.remove("mp-nav-open");

                menuToggle.setAttribute("aria-expanded", "false");

                menuToggle.textContent = "\u2630";

            });

        });

    }

    const ACCESS_KEY = "ezitech_access";

    const REFRESH_KEY = "ezitech_refresh";

    const USER_KEY = "ezitech_user";

    function getAccessToken() {

        return sessionStorage.getItem(ACCESS_KEY);

    }

    function saveSession(data) {

        sessionStorage.setItem(ACCESS_KEY, data.access);

        sessionStorage.setItem(REFRESH_KEY, data.refresh);

        sessionStorage.setItem(USER_KEY, JSON.stringify(data.user));

    }

    function clearSession() {

        sessionStorage.removeItem(ACCESS_KEY);

        sessionStorage.removeItem(REFRESH_KEY);

        sessionStorage.removeItem(USER_KEY);

    }

    function getCurrentUser() {

        try {

            return JSON.parse(sessionStorage.getItem(USER_KEY));

        } catch {

            return null;

        }

    }

    async function refreshAccessToken() {

        const refresh = sessionStorage.getItem(REFRESH_KEY);

        if (!refresh) return false;

        try {

            const response = await fetch(

                `${API_BASE_URL}/auth/token/refresh/`,

                {

                    method: "POST",

                    headers: {

                        "Content-Type": "application/json"

                    },

                    body: JSON.stringify({ refresh })

                }

            );

            if (!response.ok) {

                clearSession();

                return false;

            }

            const data = await response.json();

            sessionStorage.setItem(ACCESS_KEY, data.access);

            return true;

        } catch (error) {

            console.error("Token refresh error:", error);

            return false;

        }

    }

    async function apiRequest(path, options = {}, retry = true) {

        const headers = {

            ...(options.headers || {})

        };

        if (!(options.body instanceof FormData)) {

            headers["Content-Type"] = "application/json";

        }

        const token = getAccessToken();

        if (token) {

            headers.Authorization = `Bearer ${token}`;

        }

        let response = await fetch(`${API_BASE_URL}${path}`, {

            ...options,

            headers

        });

        if (response.status === 401 && retry && token) {

            const refreshed = await refreshAccessToken();

            if (refreshed) {

                return apiRequest(path, options, false);

            }

            clearSession();

        }

        const contentType = response.headers.get("content-type") || "";

        let data = null;

        if (contentType.includes("application/json")) {

            data = await response.json();

        } else {

            data = await response.text();

        }

        if (!response.ok) {

            const error = new Error(

                getErrorMessage(data, `Request failed (${response.status}).`)

            );

            error.status = response.status;

            error.data = data;

            throw error;

        }

        return data;

    }

    function updateAccountInfo() {
        const element = document.querySelector("#onboardingAccountInfo");
        const signInLink = document.querySelector("#navSignInLink");
        const signUpLink = document.querySelector("#navSignUpLink");
        const logoutLink = document.querySelector("#navLogoutLink");
        const user = getCurrentUser();

        if (user) {
            const fullName = [
                user.first_name,
                user.last_name
            ].filter(Boolean).join(" ");

            if (element) {
                element.textContent = `Signed in as ${fullName || user.email}`;
            }

            if (signInLink) {
                signInLink.hidden = true;
            }

            if (signUpLink) {
                signUpLink.hidden = true;
            }

            if (logoutLink) {
                logoutLink.hidden = false;
            }
        } else {
            if (element) {
                element.textContent = "Please sign in to continue.";
            }

            if (signInLink) {
                signInLink.hidden = false;
            }

            if (signUpLink) {
                signUpLink.hidden = false;
            }

            if (logoutLink) {
                logoutLink.hidden = true;
            }
        }
    }

    const logoutLink = document.querySelector("#navLogoutLink");

    if (logoutLink) {
        logoutLink.addEventListener("click", event => {
            event.preventDefault();

            clearSession();
            updateAccountInfo();

            window.location.hash = "customer-access";
        });
    }

    const registrationForm = document.querySelector("#accountRegistrationForm");

    const registrationButton = document.querySelector("#registerAccountButton");

    const registrationMessage = document.querySelector("#registrationMessage");

    if (registrationForm) {

        registrationForm.addEventListener("submit", async event => {

            event.preventDefault();

            const firstName = document.querySelector("#registerFirstName")?.value.trim() || "";

            const lastName = document.querySelector("#registerLastName")?.value.trim() || "";

            const email = document.querySelector("#registerEmail")?.value.trim() || "";

            const phone = document.querySelector("#registerPhone")?.value.trim() || "";

            const password = document.querySelector("#registerPassword")?.value || "";

            if (registrationButton) {

                registrationButton.disabled = true;

                registrationButton.textContent = "Creating account...";

            }

            showMessage(registrationMessage, "");

            try {

                await apiRequest("/auth/register/", {

                    method: "POST",

                    body: JSON.stringify({

                        first_name: firstName,

                        last_name: lastName,

                        email,

                        phone_number: phone,

                        password

                    })

                });

                showMessage(

                    registrationMessage,

                    "Account created. Signing you in...",

                    "success"

                );

                await loginUser(email, password);

                registrationForm.reset();

                showMessage(

                    registrationMessage,

                    "Your account has been created and you are now signed in.",

                    "success"

                );

            } catch (error) {

                console.error("Registration error:", error);

                showMessage(

                    registrationMessage,

                    error.message || "Unable to create your account.",

                    "error"

                );

            } finally {

                if (registrationButton) {

                    registrationButton.disabled = false;

                    registrationButton.textContent = "Create Account";

                }

            }

        });

    }

    const loginForm = document.querySelector("#accountLoginForm");

    const loginButton = document.querySelector("#loginAccountButton");

    const loginMessage = document.querySelector("#loginMessage");

    async function loginUser(email, password) {

        const data = await apiRequest("/auth/login/", {

            method: "POST",

            body: JSON.stringify({ email, password })

        });

        if (!data.access || !data.refresh || !data.user) {

            throw new Error("The server returned an incomplete login response.");

        }

        saveSession(data);

        updateAccountInfo();

        await loadExistingProfessionalProfile();

        return data;

    }

    if (loginForm) {

        loginForm.addEventListener("submit", async event => {

            event.preventDefault();

            const email = document.querySelector("#loginEmail")?.value.trim() || "";

            const password = document.querySelector("#loginPassword")?.value || "";

            if (loginButton) {

                loginButton.disabled = true;

                loginButton.textContent = "Signing in...";

            }

            showMessage(loginMessage, "");

            try {

                await loginUser(email, password);

                loginForm.reset();

                showMessage(

                    loginMessage,

                    "You are now signed in successfully.",

                    "success"

                );

            } catch (error) {

                console.error("Login error:", error);

                showMessage(

                    loginMessage,

                    error.message || "Unable to sign in.",

                    "error"

                );

            } finally {

                if (loginButton) {

                    loginButton.disabled = false;

                    loginButton.textContent = "Sign In";

                }

            }

        });

    }

    const onboardingSection = document.querySelector("#barber-registration");

    const profileStep = document.querySelector("#professionalProfileStep");

    const locationStep = document.querySelector("#professionalLocationStep");

    const profileForm = document.querySelector("#professionalApplicationForm");

    const profileButton = document.querySelector("#submitProfessionalProfile");

    const profileMessage = document.querySelector("#professionalProfileMessage");

    const locationForm = document.querySelector("#professionalLocationForm");

    const locationButton = document.querySelector("#saveProfessionalLocation");

    const locationMessage = document.querySelector("#professionalLocationMessage");

    const locationTypeInput = document.querySelector("#professionalLocationType");

    const branchNameGroup = document.querySelector("#branchNameGroup");

    const branchNameInput = document.querySelector("#professionalBranchName");

    const streetAddressGroup = document.querySelector("#streetAddressGroup");

    const streetAddressInput = document.querySelector("#professionalStreetAddress");

    const onboardingStateInput = document.querySelector("#onboardingState");

    const onboardingLgaInput = document.querySelector("#onboardingLga");

    const savedLocationsContainer = document.querySelector("#savedProfessionalLocations");

    const addAnotherLocationButton = document.querySelector("#addAnotherLocation");

    const finishApplicationButton = document.querySelector("#submitProfessionalApplication");

    const applicationStatusSection = document.querySelector("#professionalApplicationStatus");

    const applicationStatusMessage = document.querySelector("#professionalStatusMessage");

    const correctionNotice = document.querySelector("#professionalCorrectionNotice");

    const correctionNotes = document.querySelector("#professionalCorrectionNotes");

    const resubmissionSection = document.querySelector("#professionalResubmissionSection");

    const resubmissionNotes = document.querySelector("#professionalResubmissionNotes");

    const resubmitButton = document.querySelector("#resubmitProfessionalApplication");

    const resubmissionMessage = document.querySelector("#professionalResubmissionMessage");
    const businessManagementSection = document.querySelector("#businessManagementSection");
    const businessManagementName = document.querySelector("#businessManagementName");
    const businessManagementStatus = document.querySelector("#businessManagementStatus");
    const businessManagementMessage = document.querySelector("#businessManagementMessage");
    const businessStaffForm = document.querySelector("#businessStaffForm");
    const businessStaffEmail = document.querySelector("#businessStaffEmail");
    const businessStaffRole = document.querySelector("#businessStaffRole");
    const businessStaffJobTitle = document.querySelector("#businessStaffJobTitle");
    const addBusinessStaffButton = document.querySelector("#addBusinessStaffButton");
    const businessStaffFormMessage = document.querySelector("#businessStaffFormMessage");
    const businessStaffListMessage = document.querySelector("#businessStaffListMessage");
    const businessStaffList = document.querySelector("#businessStaffList");

    let currentProfessional = null;

    let savedLocations = [];

    let isCorrectionMode = false;

    let editingLocationId = null;

    function hideIndividualProfessionalSections() {
        if (profileStep) profileStep.hidden = true;
        if (locationStep) locationStep.hidden = true;
        if (applicationStatusSection) applicationStatusSection.hidden = true;
        if (profileForm) profileForm.hidden = true;
        if (correctionNotice) correctionNotice.hidden = true;
        if (resubmissionSection) resubmissionSection.hidden = true;
    }

    function getBusinessStatusLabel(status) {
        const labels = {
            PENDING: "Pending verification",
            APPROVED: "Approved",
            REJECTED: "Rejected",
            CORRECTIONS_REQUESTED: "Corrections requested"
        };

        return labels[status] || status || "Unknown status";
    }

    async function loadBusinessStaff() {
        if (!businessStaffList) return;

        businessStaffList.replaceChildren();

        showMessage(
            businessStaffListMessage,
            "Loading your team...",
            "info"
        );

        try {
            const data = await apiRequest(
                "/professionals/business/staff/"
            );

            const staffMembers = getResults(data);

            businessStaffList.replaceChildren();

            if (!staffMembers.length) {
                showMessage(
                    businessStaffListMessage,
                    "No staff members have been added yet.",
                    "info"
                );
                return;
            }

            showMessage(businessStaffListMessage, "");

            const fragment = document.createDocumentFragment();

            staffMembers.forEach(staff => {
                const card = createElement(
                    "article",
                    "mp-saved-location-item"
                );

                const fullName = [
                    staff.first_name,
                    staff.last_name
                ].filter(Boolean).join(" ");

                card.appendChild(
                    createElement(
                        "h4",
                        "mp-professional-name",
                        fullName || staff.email
                    )
                );

                card.appendChild(
                    createElement(
                        "p",
                        "mp-professional-meta",
                        staff.email
                    )
                );

                card.appendChild(
                    createElement(
                        "p",
                        "mp-professional-meta",
                        `${staff.role || "Staff"} · ${staff.job_title || "No job title"}`
                    )
                );

                const isActive = Boolean(staff.is_active);

                card.appendChild(
                    createElement(
                        "p",
                        "mp-professional-status",
                        isActive ? "Active staff member" : "Inactive staff member"
                    )
                );

                const toggleButton = createElement(
                    "button",
                    isActive ? "mp-location-delete" : "mp-location-edit",
                    isActive ? "Deactivate Staff" : "Activate Staff"
                );

                toggleButton.type = "button";

                toggleButton.addEventListener("click", async () => {
                    toggleButton.disabled = true;

                    toggleButton.textContent = "Updating...";

                    try {
                        await apiRequest(
                            `/professionals/business/staff/${staff.id}/`,
                            {
                                method: "PATCH",
                                body: JSON.stringify({
                                    is_active: !isActive
                                })
                            }
                        );

                        await loadBusinessStaff();

                        showMessage(
                            businessManagementMessage,
                            `${fullName || staff.email} has been ${isActive ? "deactivated" : "activated"
                            }.`,
                            "success"
                        );

                    } catch (error) {
                        console.error("Staff status update error:", error);

                        showMessage(
                            businessManagementMessage,
                            error.message || "Unable to update staff status.",
                            "error"
                        );

                        toggleButton.disabled = false;
                        toggleButton.textContent = isActive
                            ? "Deactivate Staff"
                            : "Activate Staff";
                    }
                });

                card.appendChild(toggleButton);

                fragment.appendChild(card);
            });

            businessStaffList.appendChild(fragment);

        } catch (error) {
            console.error("Business staff loading error:", error);

            showMessage(
                businessStaffListMessage,
                error.message || "Unable to load your staff members.",
                "error"
            );
        }
    }

    async function loadBusinessDashboard() {
        if (!businessManagementSection) return;

        hideIndividualProfessionalSections();

        businessManagementSection.hidden = false;

        showMessage(businessManagementMessage, "");

        try {
            const business = await apiRequest(
                "/professionals/business/profile/"
            );

            if (businessManagementName) {
                businessManagementName.textContent =
                    business.business_name || business.display_name || "Your Business";
            }

            const status = business.verification_status;

            showMessage(
                businessManagementStatus,
                `Business status: ${getBusinessStatusLabel(status)}`,
                status === "APPROVED" ? "success" : "info"
            );

            const canReceiveBookings =
                status === "APPROVED" && business.is_active;

            showMessage(
                businessManagementMessage,
                canReceiveBookings
                    ? "Your business is approved and active."
                    : status === "CORRECTIONS_REQUESTED"
                        ? "The administrator has requested corrections to your business application. Please review your verification notes."
                        : status === "REJECTED"
                            ? "Your business application has been rejected. Contact the administrator for guidance."
                            : "Your business is not yet available for customer bookings. You can still manage your staff.",
                canReceiveBookings ? "success" : "info"
            );

            if (businessStaffForm) {
                businessStaffForm.hidden = false;
            }

            await loadBusinessStaff();

        } catch (error) {
            console.error("Business dashboard loading error:", error);

            showMessage(
                businessManagementStatus,
                "Business profile unavailable.",
                "error"
            );

            showMessage(
                businessManagementMessage,
                error.message || "Unable to load your business profile.",
                "error"
            );

            if (businessStaffForm) {
                businessStaffForm.hidden = true;
            }
        }

        businessManagementSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    if (businessStaffForm) {
        businessStaffForm.addEventListener("submit", async event => {
            event.preventDefault();

            if (!getAccessToken()) {
                showMessage(
                    businessStaffFormMessage,
                    "Please sign in before managing staff.",
                    "error"
                );
                return;
            }

            const email = businessStaffEmail?.value.trim() || "";
            const role = businessStaffRole?.value || "";
            const jobTitle = businessStaffJobTitle?.value.trim() || "";

            if (!email || !role || !jobTitle) {
                showMessage(
                    businessStaffFormMessage,
                    "Complete all staff details before submitting.",
                    "error"
                );
                return;
            }

            if (addBusinessStaffButton) {
                addBusinessStaffButton.disabled = true;
                addBusinessStaffButton.textContent = "Adding staff...";
            }

            showMessage(businessStaffFormMessage, "");

            try {
                await apiRequest(
                    "/professionals/business/staff/",
                    {
                        method: "POST",
                        body: JSON.stringify({
                            user_email: email,
                            role,
                            job_title: jobTitle,
                            is_active: true
                        })
                    }
                );

                businessStaffForm.reset();

                showMessage(
                    businessStaffFormMessage,
                    "Staff member added successfully.",
                    "success"
                );

                await loadBusinessStaff();

            } catch (error) {
                console.error("Add business staff error:", error);

                showMessage(
                    businessStaffFormMessage,
                    error.message || "Unable to add this staff member.",
                    "error"
                );

            } finally {
                if (addBusinessStaffButton) {
                    addBusinessStaffButton.disabled = false;
                    addBusinessStaffButton.textContent = "Add Staff Member";
                }
            }
        });
    }

    function showOnboarding() {

        if (!onboardingSection) return;

        onboardingSection.hidden = false;

        onboardingSection.scrollIntoView({

            behavior: "smooth",

            block: "start"

        });

    }

    document.addEventListener("click", (event) => {

        const link = event.target.closest('a[href*="#barber-registration"]');

        if (!link) return;

        const targetUrl = new URL(link.href, window.location.href);

        if (

            targetUrl.origin !== window.location.origin ||

            targetUrl.pathname !== window.location.pathname ||

            targetUrl.hash !== "#barber-registration"

        ) {

            return;

        }

        event.preventDefault();

        showOnboarding();

    });

    function showProfileStep() {

        if (profileStep) profileStep.hidden = false;

        if (locationStep) locationStep.hidden = true;

        if (applicationStatusSection) applicationStatusSection.hidden = true;

    }

    function showLocationStep() {

        if (profileStep) profileStep.hidden = true;

        if (locationStep) locationStep.hidden = false;

        if (applicationStatusSection) applicationStatusSection.hidden = true;

    }

    function showApplicationStatus(message, status = "PENDING") {

        if (profileStep) profileStep.hidden = true;

        if (locationStep) locationStep.hidden = true;

        if (applicationStatusSection) {

            applicationStatusSection.hidden = false;

        }

        const statusLabels = {

            PENDING: "Pending verification",

            APPROVED: "Approved",

            REJECTED: "Rejected",

            CORRECTIONS_REQUESTED: "Corrections requested"

        };

        showMessage(

            applicationStatusMessage,

            `${statusLabels[status] || status}: ${message}`,

            status === "APPROVED" ? "success" : "info"

        );

    }

    async function loadOnboardingStates() {

        if (!onboardingStateInput) return;

        onboardingStateInput.disabled = true;

        onboardingStateInput.replaceChildren(

            new Option("Loading states...", "")

        );

        try {

            const data = await apiRequest("/locations/states/");

            const states = getResults(data);

            onboardingStateInput.replaceChildren(

                new Option("Select your state", "")

            );

            states.forEach(state => {

                onboardingStateInput.add(

                    new Option(state.name, state.id)

                );

            });

            if (!states.length) {

                onboardingStateInput.replaceChildren(

                    new Option("No states available", "")

                );

            }

        } catch (error) {

            console.error("Onboarding state loading error:", error);

            onboardingStateInput.replaceChildren(

                new Option("Could not load states", "")

            );

            showMessage(

                locationMessage,

                "Unable to load states. Please try again.",

                "error"

            );

        } finally {

            onboardingStateInput.disabled = false;

        }

    }

    async function loadOnboardingLgas(stateId) {

        if (!onboardingLgaInput) return;

        onboardingLgaInput.disabled = true;

        onboardingLgaInput.replaceChildren(

            new Option(

                stateId ? "Loading LGAs / Area Councils..." : "Select a state first",

                ""

            )

        );

        if (!stateId) return;

        try {

            const data = await apiRequest(

                `/locations/lgas/?state=${encodeURIComponent(stateId)}`

            );

            const lgas = getResults(data);

            onboardingLgaInput.replaceChildren(

                new Option("Select your LGA / Area Council", "")

            );

            lgas.forEach(lga => {

                onboardingLgaInput.add(

                    new Option(lga.name, lga.id)

                );

            });

            if (!lgas.length) {

                onboardingLgaInput.replaceChildren(

                    new Option("No LGAs available", "")

                );

            }

        } catch (error) {

            console.error("Onboarding LGA loading error:", error);

            onboardingLgaInput.replaceChildren(

                new Option("Could not load LGAs", "")

            );

            showMessage(

                locationMessage,

                "Unable to load LGAs for this state.",

                "error"

            );

        } finally {

            onboardingLgaInput.disabled = false;

        }

    }

    if (onboardingStateInput) {

        onboardingStateInput.addEventListener("change", () => {

            loadOnboardingLgas(onboardingStateInput.value);

        });

    }

    function updateLocationFields() {

        const locationType = locationTypeInput?.value;

        const isSalon = locationType === "SALON";

        if (branchNameGroup) {

            branchNameGroup.hidden = !isSalon;

        }

        if (streetAddressGroup) {

            streetAddressGroup.hidden = !isSalon;

        }

        if (branchNameInput) {

            branchNameInput.required = isSalon;

            if (!isSalon) branchNameInput.value = "";

        }

        if (streetAddressInput) {

            streetAddressInput.required = isSalon;

            if (!isSalon) streetAddressInput.value = "";

        }

    }

    function applyServiceModeToLocationOptions() {

        if (!locationTypeInput || !currentProfessional) return;

        const mode = currentProfessional.service_mode;

        Array.from(locationTypeInput.options).forEach(option => {

            if (!option.value) return;

            if (mode === "SALON") {

                option.disabled = option.value !== "SALON";

            } else if (mode === "HOME") {

                option.disabled = option.value !== "HOME_SERVICE";

            } else {

                option.disabled = false;

            }

        });

        const selectedOption = locationTypeInput.selectedOptions[0];

        if (selectedOption?.disabled) {

            locationTypeInput.value = "";

        }

        updateLocationFields();

    }

    if (locationTypeInput) {

        locationTypeInput.addEventListener("change", updateLocationFields);

    }

    if (profileForm) {

        profileForm.addEventListener("submit", async event => {

            event.preventDefault();

            if (!getAccessToken()) {

                showMessage(

                    profileMessage,

                    "Please sign in before applying as a professional.",

                    "error"

                );

                return;

            }

            const displayName = document.querySelector("#professionalDisplayName")?.value.trim() || "";

            const professionalType = document.querySelector("#professionalType")?.value || "";

            const experience = document.querySelector("#professionalExperience")?.value || "0";

            const bio = document.querySelector("#professionalBio")?.value.trim() || "";

            const serviceMode = document.querySelector("#professionalServiceMode")?.value || "";

            if (profileButton) {

                profileButton.disabled = true;

                profileButton.textContent = isCorrectionMode ? "Updating profile..." : "Saving profile...";

            }

            showMessage(profileMessage, "");

            try {

                const data = await apiRequest(

                    isCorrectionMode ? "/professionals/profile/" : "/professionals/apply/",

                    {

                        method: isCorrectionMode ? "PATCH" : "POST",

                        body: JSON.stringify({

                            display_name: displayName,

                            professional_type: professionalType,

                            years_of_experience: Number(experience),

                            bio,

                            service_mode: serviceMode

                        })

                    }

                );

                currentProfessional = data;

                applyServiceModeToLocationOptions();

                await loadOnboardingStates();

                await loadProfessionalLocations();

                showLocationStep();

                showMessage(

                    profileMessage,

                    isCorrectionMode

                        ? "Professional profile updated. Review your service locations and resubmit."

                        : "Professional profile saved. Now add at least one service location.",

                    "success"

                );

            } catch (error) {

                console.error("Professional profile error:", error);

                showMessage(

                    profileMessage,

                    error.message || "Unable to save professional profile.",

                    "error"

                );

            } finally {

                if (profileButton) {

                    profileButton.disabled = false;

                    profileButton.textContent = "Continue";

                }

            }

        });

    }

    function fillProfessionalProfile(profile) {

        const fields = {

            professionalDisplayName: profile.display_name,

            professionalType: profile.professional_type,

            professionalExperience: profile.years_of_experience,

            professionalBio: profile.bio,

            professionalServiceMode: profile.service_mode

        };

        Object.entries(fields).forEach(([id, value]) => {

            const input = document.getElementById(id);

            if (input && value !== undefined && value !== null) {

                input.value = value;

            }

        });

    }

    function setCorrectionMode(enabled, notes = "") {

        isCorrectionMode = enabled;

        if (correctionNotice) correctionNotice.hidden = !enabled;

        if (correctionNotes) correctionNotes.textContent = notes || "The administrator has requested changes to your application.";

        if (resubmissionSection) resubmissionSection.hidden = !enabled;

        if (finishApplicationButton) finishApplicationButton.hidden = enabled;

        if (addAnotherLocationButton) addAnotherLocationButton.hidden = !enabled && !savedLocations.length;

        if (profileButton) profileButton.textContent = enabled ? "Update Profile" : "Continue";

        if (locationButton) locationButton.textContent = "Save Location";

    }

    async function beginEditLocation(location) {

        if (!locationForm || !location) return;

        editingLocationId = location.id;

        locationForm.reset();

        if (locationTypeInput) locationTypeInput.value = location.location_type || "";

        if (onboardingStateInput) onboardingStateInput.value = String(location.state);

        await loadOnboardingLgas(location.state);

        if (onboardingLgaInput) onboardingLgaInput.value = String(location.local_government_area);

        if (branchNameInput) branchNameInput.value = location.branch_name || "";

        if (streetAddressInput) streetAddressInput.value = location.street_address || "";

        applyServiceModeToLocationOptions();

        updateLocationFields();

        locationForm.hidden = false;

        if (addAnotherLocationButton) addAnotherLocationButton.hidden = true;

        if (finishApplicationButton) finishApplicationButton.hidden = true;

        if (locationButton) locationButton.textContent = "Update Location";

        showMessage(locationMessage, "");

        locationForm.scrollIntoView({

            behavior: "smooth",

            block: "center"

        });

    }

    function renderSavedLocations() {

        if (!savedLocationsContainer) return;

        savedLocationsContainer.replaceChildren();

        if (!savedLocations.length) {

            savedLocationsContainer.appendChild(

                createElement(

                    "p",

                    "mp-saved-location-empty",

                    "No service locations added yet."

                )

            );

            return;

        }

        savedLocations.forEach(location => {

            const item = createElement("div", "mp-saved-location-item");

            const type = location.location_type === "HOME_SERVICE"

                ? "Home service"

                : "Salon / Shop";

            const name = location.branch_name

                ? `${location.branch_name} · `

                : "";

            const locationName = [

                location.local_government_area_name,

                location.state_name

            ].filter(Boolean).join(", ");

            item.appendChild(

                createElement(

                    "p",

                    "mp-saved-location-name",

                    `${name}${locationName}`

                )

            );

            item.appendChild(

                createElement(

                    "p",

                    "mp-saved-location-type",

                    type

                )

            );

            if (isCorrectionMode) {

                const actions = createElement("div", "mp-location-actions");

                const editButton = createElement("button", "mp-location-edit", "Edit");

                editButton.type = "button";

                editButton.addEventListener("click", () => beginEditLocation(location));

                const deleteButton = createElement("button", "mp-location-delete", "Delete");

                deleteButton.type = "button";

                deleteButton.addEventListener("click", () => deleteProfessionalLocation(location));

                actions.append(editButton, deleteButton);

                item.appendChild(actions);

            }

            savedLocationsContainer.appendChild(item);

        });

    }

    async function deleteProfessionalLocation(location) {

        if (!isCorrectionMode || !location?.id) return;

        const confirmed = window.confirm(

            "Are you sure you want to delete this service location?"

        );

        if (!confirmed) return;

        try {

            await apiRequest(`/professionals/locations/${location.id}/`, {

                method: "DELETE"

            });

            if (editingLocationId === location.id) {

                editingLocationId = null;

                if (locationForm) locationForm.reset();

                if (locationForm) locationForm.hidden = true;

            }

            await loadProfessionalLocations();

            showMessage(

                locationMessage,

                "Service location deleted successfully.",

                "success"

            );

        } catch (error) {

            console.error("Delete professional location error:", error);

            showMessage(

                locationMessage,

                error.message || "Unable to delete this service location.",

                "error"

            );

        }

    }

    if (locationForm) {

        locationForm.addEventListener("submit", async event => {

            event.preventDefault();

            if (!currentProfessional) {

                showMessage(

                    locationMessage,

                    "Save your professional profile first.",

                    "error"

                );

                return;

            }

            const locationType = locationTypeInput?.value || "";

            const stateId = onboardingStateInput?.value || "";

            const lgaId = onboardingLgaInput?.value || "";

            const branchName = branchNameInput?.value.trim() || "";

            const streetAddress = streetAddressInput?.value.trim() || "";

            if (!locationType || !stateId || !lgaId) {

                showMessage(

                    locationMessage,

                    "Select a location type, state and LGA / Area Council.",

                    "error"

                );

                return;

            }

            const payload = {

                location_type: locationType,

                state: Number(stateId),

                local_government_area: Number(lgaId),

                branch_name: locationType === "SALON" ? branchName : "",

                street_address: locationType === "SALON" ? streetAddress : ""

            };

            if (locationButton) {

                locationButton.disabled = true;

                locationButton.textContent = editingLocationId ? "Updating location..." : "Saving location...";

            }

            showMessage(locationMessage, "");

            try {

                const path = editingLocationId

                    ? `/professionals/locations/${editingLocationId}/`

                    : "/professionals/locations/";

                await apiRequest(path, {

                    method: editingLocationId ? "PATCH" : "POST",

                    body: JSON.stringify(payload)

                });

                editingLocationId = null;

                await loadProfessionalLocations();

                locationForm.reset();

                updateLocationFields();

                locationForm.hidden = true;

                if (addAnotherLocationButton) {

                    addAnotherLocationButton.hidden = isCorrectionMode ? false : !savedLocations.length;

                }

                if (finishApplicationButton) {

                    finishApplicationButton.hidden = isCorrectionMode || !savedLocations.length;

                }

                showMessage(

                    locationMessage,

                    "Service location saved successfully.",

                    "success"

                );

            } catch (error) {

                console.error("Professional location error:", error);

                showMessage(

                    locationMessage,

                    error.message || "Unable to save this location.",

                    "error"

                );

            } finally {

                if (locationButton) {

                    locationButton.disabled = false;

                    locationButton.textContent = "Save Location";

                }

            }

        });

    }

    async function loadProfessionalLocations() {

        const data = await apiRequest("/professionals/locations/");

        savedLocations = getResults(data);

        renderSavedLocations();

        const hasLocations = savedLocations.length > 0;

        if (addAnotherLocationButton) {

            addAnotherLocationButton.hidden = isCorrectionMode ? false : !hasLocations;

        }

        if (finishApplicationButton) {

            finishApplicationButton.hidden = !hasLocations || isCorrectionMode;

        }

        if (resubmissionSection) resubmissionSection.hidden = !isCorrectionMode;

        if (locationForm && !editingLocationId && !isCorrectionMode && hasLocations) {

            locationForm.hidden = true;

        }

        if (locationForm && isCorrectionMode && !editingLocationId) {

            locationForm.hidden = true;

        }

        return savedLocations;

    }

    if (addAnotherLocationButton) {

        addAnotherLocationButton.addEventListener("click", () => {

            editingLocationId = null;

            if (locationForm) {

                locationForm.reset();

                locationForm.hidden = false;

            }

            if (locationButton) locationButton.textContent = "Save Location";

            if (addAnotherLocationButton) {

                addAnotherLocationButton.hidden = true;

            }

            if (finishApplicationButton) {

                finishApplicationButton.hidden = true;

            }

            if (onboardingStateInput) {

                onboardingStateInput.value = "";

            }

            if (onboardingLgaInput) {

                onboardingLgaInput.replaceChildren(

                    new Option("Select a state first", "")

                );

                onboardingLgaInput.disabled = true;

            }

            updateLocationFields();

            showMessage(locationMessage, "");

        });

    }

    if (finishApplicationButton) {

        finishApplicationButton.addEventListener("click", async () => {

            try {

                await loadProfessionalLocations();

                if (!savedLocations.length) {

                    showMessage(

                        locationMessage,

                        "Add at least one service location before finishing.",

                        "error"

                    );

                    return;

                }

                const profile = await apiRequest("/professionals/profile/");

                currentProfessional = profile;

                const status = profile.verification_status || "PENDING";

                showApplicationStatus(

                    status === "PENDING"

                        ? "Your professional application and service location have been saved. Your profile is awaiting verification."

                        : status === "APPROVED"

                            ? "Your professional profile has been approved."

                            : "Your professional application was rejected. Please review your verification notes.",

                    status

                );

                if (status === "REJECTED" && profile.verification_notes) {

                    showMessage(

                        applicationStatusMessage,

                        `Rejected: ${profile.verification_notes}`,

                        "error"

                    );

                }

            } catch (error) {

                console.error("Application completion error:", error);

                showMessage(

                    locationMessage,

                    error.message || "Unable to retrieve your application status.",

                    "error"

                );

            }

        });

    }

    if (resubmitButton) {

        resubmitButton.addEventListener("click", async () => {

            const notes = resubmissionNotes?.value.trim() || "";

            if (!notes) {

                showMessage(

                    resubmissionMessage,

                    "Explain the corrections you have made before resubmitting.",

                    "error"

                );

                resubmissionNotes?.focus();

                return;

            }

            resubmitButton.disabled = true;

            resubmitButton.textContent = "Resubmitting...";

            showMessage(resubmissionMessage, "");

            try {

                const data = await apiRequest("/professionals/resubmit/", {

                    method: "POST",

                    body: JSON.stringify({ notes })

                });

                if (currentProfessional) {

                    currentProfessional.verification_status = data.verification_status || "PENDING";

                    currentProfessional.is_available = false;

                }

                setCorrectionMode(false);

                if (correctionNotice) correctionNotice.hidden = true;

                if (resubmissionSection) resubmissionSection.hidden = true;

                if (resubmissionNotes) resubmissionNotes.value = "";

                showApplicationStatus(

                    data.message || "Your application has been resubmitted and is awaiting verification.",

                    "PENDING"

                );

            } catch (error) {

                console.error("Professional resubmission error:", error);

                showMessage(

                    resubmissionMessage,

                    error.message || "Unable to resubmit your application.",

                    "error"

                );

            } finally {

                resubmitButton.disabled = false;

                resubmitButton.textContent = "Resubmit Application";

            }

        });

    }

    async function loadExistingProfessionalProfile() {

        if (!getAccessToken()) return;

        updateAccountInfo();

        try {

            const profile = await apiRequest("/professionals/profile/");

            currentProfessional = profile;

            if (businessManagementSection) {
                businessManagementSection.hidden = true;
            }

            if (profile.account_type === "BUSINESS") {
                if (onboardingSection) {
                    onboardingSection.hidden = false;
                }

                await loadBusinessDashboard();
                return;
            }

            if (onboardingSection) {
                onboardingSection.hidden = false;
            }

            fillProfessionalProfile(profile);

            await loadOnboardingStates();

            await loadProfessionalLocations();

            applyServiceModeToLocationOptions();

            if (profile.verification_status === "CORRECTIONS_REQUESTED") {

                setCorrectionMode(true, profile.verification_notes || "");

                if (correctionNotes) {

                    correctionNotes.textContent = profile.verification_notes || "Please review and update your application.";

                }

                if (profileForm) profileForm.hidden = false;

                if (profileStep) profileStep.hidden = false;

                if (locationStep) locationStep.hidden = true;

                if (resubmissionSection) resubmissionSection.hidden = true;

                showProfileStep();

                return;

            }

            setCorrectionMode(false);

            if (profile.verification_status === "PENDING" ||

                profile.verification_status === "REJECTED") {

                if (savedLocations.length > 0) {

                    showApplicationStatus(

                        profile.verification_status === "PENDING"

                            ? "Your application is awaiting verification."

                            : profile.verification_notes || "Your application needs attention.",

                        profile.verification_status

                    );

                } else {

                    showLocationStep();

                }

            } else if (profile.verification_status === "APPROVED") {

                showApplicationStatus(

                    "Your professional profile is approved and can be displayed in the marketplace.",

                    "APPROVED"

                );

            }

        } catch (error) {

            if (error.status === 404) {

                currentProfessional = null;

                savedLocations = [];

                isCorrectionMode = false;

                if (profileForm) profileForm.reset();

                showProfileStep();

                return;

            }

            console.error("Existing professional profile error:", error);

        }

    }

    if (getAccessToken()) {

        updateAccountInfo();

        loadExistingProfessionalProfile().catch(error => {

            console.error("Session initialization error:", error);

        });

    }

    const searchButton = document.querySelector("#searchBarbers");

    const stateInput = document.querySelector("#state");

    const cityInput = document.querySelector("#city");

    const serviceInput = document.querySelector("#serviceType");

    const searchNotice = document.querySelector("#searchNotice");

    const resultsSection = document.querySelector("#barberResultsSection");

    const resultsSummary = document.querySelector("#barberResultsSummary");

    const resultsContainer = document.querySelector("#barberResults");

    async function loadSearchStates() {

        if (!stateInput) return;

        stateInput.disabled = true;

        stateInput.replaceChildren(

            new Option("Loading states...", "")

        );

        try {

            const response = await fetch(`${API_BASE_URL}/locations/states/`);

            if (!response.ok) {

                throw new Error("Unable to load states.");

            }

            const data = await response.json();

            const states = getResults(data);

            stateInput.replaceChildren(

                new Option("Select your state", "")

            );

            states.forEach(state => {

                stateInput.add(new Option(state.name, state.id));

            });

            if (!states.length) {

                stateInput.replaceChildren(

                    new Option("No states available", "")

                );

                if (searchNotice) {

                    searchNotice.textContent = "No states are currently available.";

                }

            }

        } catch (error) {

            console.error("Search state loading error:", error);

            stateInput.replaceChildren(

                new Option("Could not load states", "")

            );

            if (searchNotice) {

                searchNotice.textContent =

                    "We could not load the states. Check your connection and try again.";

            }

        } finally {

            stateInput.disabled = false;

        }

    }

    async function loadSearchLgas(stateId) {

        if (!cityInput) return;

        cityInput.disabled = true;

        cityInput.replaceChildren(

            new Option(

                stateId ? "Loading LGAs / Area Councils..." : "Select a state first",

                ""

            )

        );

        if (!stateId) return;

        try {

            const response = await fetch(

                `${API_BASE_URL}/locations/lgas/?state=${encodeURIComponent(stateId)}`

            );

            if (!response.ok) {

                throw new Error("Unable to load LGAs.");

            }

            const data = await response.json();

            const lgas = getResults(data);

            cityInput.replaceChildren(

                new Option("All LGAs / Area Councils", "")

            );

            lgas.forEach(lga => {

                cityInput.add(new Option(lga.name, lga.id));

            });

            if (!lgas.length) {

                cityInput.replaceChildren(

                    new Option("No LGAs available", "")

                );

            }

        } catch (error) {

            console.error("Search LGA loading error:", error);

            cityInput.replaceChildren(

                new Option("Could not load LGAs", "")

            );

            if (searchNotice) {

                searchNotice.textContent =

                    "We could not load the LGAs for this state. Please try again.";

            }

        } finally {

            cityInput.disabled = false;

        }

    }

    if (stateInput) {

        stateInput.addEventListener("change", () => {

            loadSearchLgas(stateInput.value);

        });

    }

    function renderProfessionals(professionals) {

        if (!resultsContainer) return;

        resultsContainer.replaceChildren();

        if (!professionals.length) {

            resultsContainer.appendChild(

                createElement(

                    "div",

                    "mp-result-empty",

                    "No approved barbers were found in this area yet. Try another LGA or state."

                )

            );

            return;

        }

        const fragment = document.createDocumentFragment();

        professionals.forEach(professional => {

            const card = createElement("article", "mp-professional-card");

            card.appendChild(

                createElement(

                    "h3",

                    "mp-professional-name",

                    professional.display_name || "Unnamed professional"

                )

            );

            card.appendChild(

                createElement(

                    "p",

                    "mp-professional-type",

                    getProfessionalTypeLabel(professional.professional_type)

                )

            );

            card.appendChild(

                createElement(

                    "p",

                    "mp-professional-meta",

                    getServiceModeLabel(professional.service_mode)

                )

            );

            if (professional.bio) {

                card.appendChild(

                    createElement("p", "mp-professional-bio", professional.bio)

                );

            }

            if (Number(professional.years_of_experience) > 0) {

                const years = Number(professional.years_of_experience);

                card.appendChild(

                    createElement(

                        "p",

                        "mp-professional-meta",

                        `${years} ${years === 1 ? "year" : "years"} of experience`

                    )

                );

            }

            const locations = Array.isArray(professional.locations)

                ? professional.locations

                : [];

            if (locations.length) {

                card.appendChild(

                    createElement(

                        "h4",

                        "mp-professional-location-heading",

                        "Service locations"

                    )

                );

                const locationList = createElement(

                    "div",

                    "mp-professional-locations"

                );

                locations.forEach(location => {

                    const locationParts = [

                        location.local_government_area,

                        location.state

                    ].filter(Boolean);

                    const locationName = locationParts.join(", ");

                    const locationType =

                        location.location_type === "HOME_SERVICE"

                            ? "Home service"

                            : "Salon / Shop";

                    const branchName =

                        location.location_type === "SALON" && location.branch_name

                            ? `${location.branch_name} \u00B7 `

                            : "";

                    locationList.appendChild(

                        createElement(

                            "p",

                            "mp-professional-location",

                            `${branchName}${locationName} \u00B7 ${locationType}`

                        )

                    );

                });

                card.appendChild(locationList);

            }

            card.appendChild(

                createElement(

                    "p",

                    "mp-professional-status",

                    "Verified professional"

                )

            );

            fragment.appendChild(card);

        });

        resultsContainer.appendChild(fragment);

    }

    async function searchBarbers() {

        if (

            !searchButton ||

            !stateInput ||

            !cityInput ||

            !serviceInput ||

            !searchNotice ||

            !resultsSection ||

            !resultsSummary ||

            !resultsContainer

        ) {

            return;

        }

        const stateId = stateInput.value;

        const lgaId = cityInput.value;

        const service = serviceInput.value;

        if (!stateId) {

            searchNotice.textContent = "Please select a state before searching.";

            stateInput.focus();

            return;

        }

        const stateName =

            stateInput.options[stateInput.selectedIndex].text;

        const lgaName = lgaId

            ? cityInput.options[cityInput.selectedIndex].text

            : "";

        const serviceModes = {

            all: "",

            home: "HOME",

            shop: "SALON"

        };

        const serviceLabels = {

            all: "Any booking option",

            home: "Home service",

            shop: "Visit a barbershop"

        };

        const params = new URLSearchParams({

            professional_type: "BARBER",

            state: stateId

        });

        if (lgaId) {

            params.set("local_government_area", lgaId);

        }

        if (serviceModes[service]) {

            params.set("service_mode", serviceModes[service]);

        }

        const locationDescription = lgaName

            ? `${lgaName}, ${stateName}`

            : stateName;

        searchButton.disabled = true;

        searchButton.textContent = "Searching...";

        searchNotice.textContent =

            `Searching for barbers in ${locationDescription}...`;

        resultsSection.hidden = false;

        resultsSummary.textContent = "Loading available professionals...";

        resultsContainer.replaceChildren(

            createElement(

                "p",

                "mp-result-loading",

                "Please wait while we find available barbers."

            )

        );

        try {

            const response = await fetch(

                `${API_BASE_URL}/professionals/public/?${params.toString()}`

            );

            if (!response.ok) {

                throw new Error(`Search failed. Server returned ${response.status}.`);

            }

            const data = await response.json();

            const professionals = getResults(data);

            renderProfessionals(professionals);

            resultsSummary.textContent =

                `${professionals.length} approved ${professionals.length === 1 ? "barber" : "barbers"} found in ${locationDescription}.`;

            searchNotice.textContent =

                `Search complete: ${locationDescription} | ${serviceLabels[service] || serviceLabels.all}.`;

            resultsSection.scrollIntoView({

                behavior: "smooth",

                block: "start"

            });

        } catch (error) {

            console.error("Barber search error:", error);

            resultsContainer.replaceChildren(

                createElement(

                    "p",

                    "mp-result-error",

                    "We could not connect to the marketplace. Make sure the Django backend is running and try again."

                )

            );

            resultsSummary.textContent = "Unable to load barber listings.";

            searchNotice.textContent =

                "Something went wrong while searching. Please try again.";

        } finally {

            searchButton.disabled = false;

            searchButton.textContent = "Search Barbers";

        }

    }

    if (searchButton) {

        searchButton.addEventListener("click", searchBarbers);

    }

    if (stateInput) {

        loadSearchStates();

    }

    if (locationTypeInput) {

        updateLocationFields();

    }

    updateAccountInfo();

});