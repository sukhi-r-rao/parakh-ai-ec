/** Landing page copy (frontend specification section 7). Plain words, no hype. */
export const copy = {
  hero: {
    eyebrow: "Deepfake & voice-scam checker · Built for India",
    lead: "Parakh tests photos, voice notes, videos and text for signs of AI generation, shows you the evidence, and tells you honestly when it can't be sure.",
    primary: "Check a file",
    secondary: "See how it works",
    small: "Free · No sign-up needed · Files deleted within 24 hours",
  },
  problem: {
    eyebrow: "The problem",
    title: ["It sounded", "exactly like him."],
    body: "A few seconds of someone's voice is now enough to clone it. Scam calls and voice notes use cloned voices of family members, and deepfake videos put words in famous faces. By the time a file reaches you, it has been forwarded, compressed and stripped of any clue to where it came from.",
    body2: "Parakh is built for exactly that file: the one in your chat right now.",
    message: "Papa, I'm in trouble. Please send ₹20,000 to this UPI ID now, I'll explain later.",
  },
  how: {
    eyebrow: "How it works",
    title: "How Parakh tests a file",
    steps: [
      {
        title: "Drop in the file",
        body: "Paste text or upload a photo, voice note or video, straight from a forward. No account needed.",
      },
      {
        title: "Read the evidence",
        body: "Specialist models examine the file the way an expert would: regions of an image, seconds of audio, frames of video, and any provenance data that survived.",
      },
      {
        title: "Get an honest answer",
        body: "You get one of three answers, with reasons. When the evidence isn't strong enough, Parakh says Inconclusive instead of guessing.",
      },
    ],
  },
  kinds: {
    eyebrow: "What it checks",
    title: ["Four kinds of file.", "One careful process."],
    voice:
      "Looks for synthetic-speech patterns second by second. The model has learned from English speech so far.",
    photo: "Spots fully AI-generated images and shows which regions influenced the model.",
    video: "Checks faces frame by frame, checks the audio track, and shows exactly when.",
    text: "An honest, clearly-labelled estimate for English text. Never proof on its own.",
  },
  family: {
    eyebrow: "Family voice check",
    title: "Is this really them?",
    body: "Upload a voice note you know is genuine and the one you're unsure about. Parakh checks two things separately: whether it's the same voice, and whether that voice shows signs of being synthetic.",
    advice:
      "The voice resembles the person but shows synthetic speech indicators. It may be a voice clone. Call them back on a number you already know.",
  },
  honest: {
    eyebrow: "Honest by design",
    title: "Three answers. One of them is “not sure.”",
    quote: "A tool that is never unsure is a tool you shouldn't trust.",
    outcomes: [
      {
        key: "indicators_detected",
        meaning: "The evidence points to AI generation or manipulation.",
        next: "Don't act on it. Verify with the person or source directly.",
        why: "Several parts of the file scored high on patterns that AI tools leave behind, and the model was confident enough to say so.",
      },
      {
        key: "no_strong_indicators",
        meaning: "Parakh didn't find strong signs. That is not proof it's genuine.",
        next: "Still verify anything important, especially requests for money.",
        why: "A new or well-made fake can look clean to any detector, which is why this answer never says the file is real.",
      },
      {
        key: "inconclusive",
        meaning: "The evidence isn't strong enough either way, so Parakh won't guess.",
        next: "Try a longer or clearer file, or verify another way.",
        why: "Unfamiliar content, a very short clip, heavy compression, or scores near the boundary.",
      },
    ],
  },
  india: {
    eyebrow: "Built for India",
    title: "Built for how files reach you.",
    points: [
      "Planned tests: WhatsApp-style compression and files forwarded more than once.",
      "Planned: voice detection in Hindi and other Indian languages, not just English.",
      "Planned: audio played through a phone speaker and recorded again, the way scam audio often arrives.",
    ],
    stops: [
      "Original",
      "Compressed",
      "Forwarded",
      "Forwarded again",
      "Played on speaker, re-recorded",
    ],
    marquee: "Parakh · Test · Evidence · Verify · Truth ·",
    researchTitle: "Questions this project sets out to answer.",
    pending: "Results will appear here once the evaluation is complete.",
  },
  telegram: {
    eyebrow: "Telegram",
    title: "Forward it. Get an answer.",
    body: "Send any photo, voice note or video to Parakh Verify on Telegram and get the result in the same chat.",
    pending: "The bot is being set up. This is an example conversation.",
    reply: [
      ["Result:", "Indicators of AI generation detected"],
      ["", "Voice shows synthetic speech patterns in 3 of 7 segments (0:04–0:10)"],
      ["", "No provenance information found"],
    ],
    reply2: "Automated check, not proof. Verify with the person directly.",
  },
  trust: {
    keepTitle: "What happens to your file",
    keep: [
      "Files are deleted within 24 hours.",
      "Your file never leaves Parakh's own servers. No third-party AI services.",
      "No account needed. If you sign in, you can delete your history any time.",
    ],
    cantTitle: "What Parakh can't do",
    cant: [
      "It can't prove who made a file or certify it as genuine.",
      "It can't tell you whether a claim is true.",
      "It can miss content from brand-new AI tools, and heavily edited or compressed files.",
    ],
    close: "Got a file you're not sure about?",
  },
  footer: {
    tagline: "Know before you trust.",
    note: "A final-year engineering project.",
  },
};
