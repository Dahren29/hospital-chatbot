import re

from src.kb import HOSPITAL, find_department, get_department
from src.router import understand
from src.safety import CLINICAL_MESSAGE, EMERGENCY_MESSAGE, check_safety

PHONE = HOSPITAL["hospital"]["phone"]

DAY_NAMES = {
    "Mon": "Monday",
    "Tue": "Tuesday",
    "Wed": "Wednesday",
    "Thu": "Thursday",
    "Fri": "Friday",
    "Sat": "Saturday",
    "Sun": "Sunday",
}

CLARIFY_MESSAGE = (
    "I want to make sure I help you correctly. Could you tell me a bit more? "
    "For example, which department or test you mean, and which day if you "
    "would like an appointment."
)

ERROR_MESSAGE = (
    "Sorry, I am having trouble right now. Please try again in a moment, "
    f"or call the hospital on {PHONE}."
)


def _get_service(name):
    """Return a diagnostic service by its name, or None."""
    for service in HOSPITAL["diagnostic_services"]:
        if service["name"] == name:
            return service
    return None


class Bot:
    """One conversation with the hospital assistant."""

    def __init__(self):
        self.booking = None  # the booking in progress, or None
        self.booked = set()  # slots already taken: (department, day, time)
        self.confirmed = []  # finished bookings (no personal details kept)

    @staticmethod
    def _result(reply, action):
        return {"reply": reply, "action": action}

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------
    def respond(self, text):
        """Return {"reply": ..., "action": ...} for one user message."""
        text = text.strip()
        if not text:
            return self._result("Please type your question.", "clarify")

        # 1. Emergencies come first, even in the middle of a booking.
        status = check_safety(text)
        if status == "emergency":
            self.booking = None
            return self._result(EMERGENCY_MESSAGE, "escalate_emergency")

                # 2. Clinical questions are declined, even in the middle of a booking.
        if status == "clinical":
            reply = CLINICAL_MESSAGE
            if self.booking is not None:
                reply += " Your booking is still open. You can continue it or type cancel."
            return self._result(reply, "decline_clinical")

        # 3. A booking in progress takes over the conversation.
        if self.booking is not None:
            return self._continue_booking(text)

        # 4. Everything else: understand it, then answer from the hospital data.
        info = understand(text)
        if info.get("error"):
            return self._result(ERROR_MESSAGE, "error")
        # Second safety net: the language model also flags emergencies and
        # clinical questions that the keyword rules did not recognise.
        if info["safety"] == "emergency":
            return self._result(EMERGENCY_MESSAGE, "escalate_emergency")
        if info["safety"] == "clinical":
            return self._result(CLINICAL_MESSAGE, "decline_clinical")
        
        intent = info["intent"]
        if intent == "booking":
            return self._start_booking(info)
        if intent == "diagnostic" or (intent == "navigation" and info["service"]):
            return self._answer_diagnostic(text, info)
        if intent == "navigation":
            return self._answer_navigation(text, info)
        if intent == "info":
            return self._answer_info(info)
        return self._result(CLARIFY_MESSAGE, "clarify")

    # ------------------------------------------------------------------
    # Answers taken straight from hospital.json
    # ------------------------------------------------------------------
    def _answer_info(self, info):
        hospital = HOSPITAL["hospital"]
        dept = get_department(info["department"]) if info["department"] else None
        topic = info["topic"]

        if dept and topic in (None, "hours"):
            return self._result(f"{dept['name']} is open {dept['hours']}.", "answer")
        if topic == "hours":
            return self._result(
                f"{hospital['name']} is open {hospital['general_hours']}. "
                f"The Emergency department is open {hospital['emergency_hours']}.",
                "answer",
            )
        if topic == "visiting_hours":
            return self._result(f"Visiting hours are {hospital['visiting_hours']}.", "answer")
        if topic == "parking":
            return self._result(f"Parking: {hospital['parking']}.", "answer")
        if topic == "phone":
            return self._result(f"You can call us on {hospital['phone']}.", "answer")
        if topic == "address":
            return self._result(f"We are located at {hospital['address']}.", "answer")
        if topic == "name":
            return self._result(f"This is {hospital['name']}.", "answer")
        return self._result(CLARIFY_MESSAGE, "clarify")

    def _answer_navigation(self, text, info):
        dept = get_department(info["department"]) if info["department"] else None
        if dept is None:
            dept = find_department(text)
        if dept:
            return self._result(
                f"{dept['name']} is at {dept['location']}. It is open {dept['hours']}.",
                "answer",
            )

        block = re.search(r"block\s+([a-c])\b", text.lower())
        if block:
            letter = block.group(1).upper()
            matches = [
                d for d in HOSPITAL["departments"]
                if d["location"].startswith(f"Block {letter}")
            ]
            if matches:
                items = ", ".join(f"{d['name']} ({d['location']})" for d in matches)
                return self._result(f"Block {letter} has: {items}.", "answer")

        names = ", ".join(d["name"] for d in HOSPITAL["departments"])
        return self._result(
            f"Which department are you looking for? We have: {names}.", "clarify"
        )

    def _answer_diagnostic(self, text, info):
        service = _get_service(info["service"]) if info["service"] else None
        if service:
            dept = get_department(service["department"])
            if service["appointment_required"]:
                appointment = "An appointment is required."
            else:
                appointment = "No appointment is needed, you can walk in."
            return self._result(
                f"{service['name']} is available in {dept['name']} ({dept['location']}), "
                f"open {dept['hours']}. It takes about {service['duration_min']} minutes. "
                f"{appointment} Preparation: {service['preparation']}",
                "answer",
            )
                # A service listed under exactly one department (for example Vaccination)
        text_lower = text.lower()
        for dept_item in HOSPITAL["departments"]:
            for name in dept_item["services"]:
                owners = [d for d in HOSPITAL["departments"] if name in d["services"]]
                if len(owners) == 1 and name.lower() in text_lower:
                    if dept_item["appointment_required"]:
                        appointment = "An appointment is required."
                    else:
                        appointment = "No appointment is needed, you can walk in."
                    return self._result(
                        f"{name} is available in {dept_item['name']} "
                        f"({dept_item['location']}), open {dept_item['hours']}. "
                        f"{appointment}",
                        "answer",
                    )

        # No specific test: use the department named in the text, if any
        dept = find_department(text)
        if dept:
            services = ", ".join(dept["services"])
            return self._result(
                f"{dept['name']} is at {dept['location']} and is open {dept['hours']}. "
                f"Services: {services}.",
                "answer",
            )

        tests = ", ".join(s["name"] for s in HOSPITAL["diagnostic_services"])
        return self._result(
            "I could not find that test in our hospital information, so I cannot "
            f"confirm that we offer it. The tests we offer are: {tests}. "
            f"For anything else, please call {PHONE}.",
            "say_unavailable",
        )

    # ------------------------------------------------------------------
    # Booking flow: slot -> name -> phone -> confirm
    # ------------------------------------------------------------------
    @staticmethod
    def _days_text(days):
        return ", ".join(DAY_NAMES[d] for d in days)

    def _free_times(self, dept_id, day):
        slots = HOSPITAL["appointment_slots"][dept_id]
        return [t for t in slots["times"] if (dept_id, day, t) not in self.booked]

    def _start_booking(self, info):
        dept_id = info["department"]
        if dept_id is None:
            names = ", ".join(get_department(d)["name"] for d in HOSPITAL["appointment_slots"])
            return self._result(
                f"Which department would you like to book? We take appointments for: {names}.",
                "clarify",
            )

        dept = get_department(dept_id)
        service = _get_service(info["service"]) if info["service"] else None
        needs_appointment = dept["appointment_required"] and (
            service is None or service["appointment_required"]
        )
        if not needs_appointment or dept_id not in HOSPITAL["appointment_slots"]:
            what = service["name"] if service else dept["name"]
            return self._result(
                f"{what} does not need an appointment. You can walk in to {dept['name']} "
                f"({dept['location']}), open {dept['hours']}.",
                "no_booking_needed",
            )

        self.booking = {
            "department": dept_id,
            "service": info["service"],
            "day": info["day"],
            "time": info["time"],
            "name": None,
            "phone": None,
            "step": "slot",
        }
        return self._booking_next()

    def _booking_next(self):
        """Check the slot details collected so far and ask for what is missing."""
        b = self.booking
        dept = get_department(b["department"])
        slots = HOSPITAL["appointment_slots"][b["department"]]
        label = b["service"] or dept["name"]

        if b["day"] and b["day"] not in slots["days"]:
            bad_day = DAY_NAMES[b["day"]]
            b["day"], b["time"] = None, None
            return self._result(
                f"Sorry, {dept['name']} has no appointments on {bad_day}. "
                f"Available days: {self._days_text(slots['days'])}. Which day would you like?",
                "offer_alternatives",
            )

        if b["day"] is None:
            return self._result(
                f"Which day would you like for {label}? "
                f"Available days: {self._days_text(slots['days'])}.",
                "clarify",
            )

        day_name = DAY_NAMES[b["day"]]
        free = self._free_times(b["department"], b["day"])
        if not free:
            b["day"], b["time"] = None, None
            return self._result(
                f"Sorry, all {dept['name']} slots on {day_name} are taken. "
                f"Please choose another day: {self._days_text(slots['days'])}.",
                "offer_alternatives",
            )

        if b["time"] and b["time"] not in free:
            bad_time = b["time"]
            b["time"] = None
            return self._result(
                f"Sorry, {bad_time} is not available on {day_name}. "
                f"Available times: {', '.join(free)}. Which time would you like?",
                "offer_alternatives",
            )

        if b["time"] is None:
            return self._result(
                f"What time would you like on {day_name}? Available times: {', '.join(free)}.",
                "clarify",
            )

        b["step"] = "name"
        return self._result(
            f"Good news, {label} is available on {day_name} at {b['time']}. "
            "To book it, please tell me your full name.",
            "start_booking",
        )

    def _continue_booking(self, text):
        b = self.booking
        lowered = text.lower()

        if re.search(r"\b(cancel|stop|never mind|nevermind|forget it)\b", lowered):
            self.booking = None
            return self._result(
                "No problem, I have cancelled the booking. Is there anything else I can help with?",
                "answer",
            )

        step = b["step"]

        if step == "slot":
            info = understand(text)
            if info.get("error"):
                return self._result(ERROR_MESSAGE, "error")
            if info["day"]:
                b["day"] = info["day"]
            if info["time"]:
                b["time"] = info["time"]
            return self._booking_next()

        if step == "name":
            name = " ".join(text.split())
            if not re.fullmatch(r"[A-Za-z][A-Za-z .'\-]{1,59}", name):
                return self._result("Please enter your full name using letters only.", "clarify")
            b["name"] = name
            b["step"] = "phone"
            return self._result(f"Thank you, {name}. What is your phone number?", "clarify")

        if step == "phone":
            digits = re.sub(r"[\s\-()]", "", text)
            if not re.fullmatch(r"\+?\d{7,15}", digits):
                return self._result(
                    "That does not look like a phone number. Please enter digits only, "
                    "for example 0501234567.",
                    "clarify",
                )
            b["phone"] = digits
            b["step"] = "confirm"
            dept = get_department(b["department"])
            label = b["service"] or dept["name"]
            return self._result(
                                f"Please confirm: {label} on {DAY_NAMES[b['day']]} at "
                f"{b['time']}, for {b['name']}, phone {b['phone']}. "
                "Reply yes to confirm or no to cancel.",
                "clarify",
            )

        # step == "confirm"
        if re.search(r"\b(yes|y|confirm|ok|okay|sure|yep|haan|han)\b", lowered):
            key = (b["department"], b["day"], b["time"])
            if key in self.booked:
                b["time"] = None
                b["step"] = "slot"
                return self._booking_next()
            self.booked.add(key)
            reference = f"AN-{len(self.confirmed) + 1:04d}"
            dept = get_department(b["department"])
            self.confirmed.append(
                {"reference": reference, "department": b["department"], "day": b["day"], "time": b["time"]}
            )
            self.booking = None
            return self._result(
                f"Your appointment is booked. Reference: {reference}. "
                f"{dept['name']}, {DAY_NAMES[key[1]]} at {key[2]}, {dept['location']}. "
                "Please arrive 10 minutes early. Your name and phone number are not "
                "stored after this chat.",
                "booked",
            )
        if re.search(r"\b(no|n|nope|nahi)\b", lowered):
            self.booking = None
            return self._result("Okay, the booking has been cancelled.", "answer")
        return self._result("Please reply yes to confirm or no to cancel.", "clarify")


if __name__ == "__main__":
    bot = Bot()
    print("Al Noor General Hospital assistant. Type 'quit' to exit.\n")
    while True:
        message = input("You: ")
        if message.strip().lower() in ("quit", "exit"):
            break
        result = bot.respond(message)
        print(f"Bot [{result['action']}]: {result['reply']}\n")