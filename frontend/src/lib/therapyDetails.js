// Extra, therapy-specific text for each therapy page: what families usually ask about, what a session looks like,
// and a few common questions. Written in general terms for the center to review; every field is editable in
// Admin → Website content → Therapies. FAQs are stored one per line as "Question | Answer".
export const THERAPY_DETAILS = {
  'speech-therapy': {
    asks: [
      'Few words or sentences compared with other children of the same age',
      'Speech that family members or teachers find hard to understand',
      'Difficulty following instructions or answering questions',
      'Frustration when trying to ask for things or share ideas',
      'Interest in pictures, signs or a communication device (AAC)',
    ],
    session:
      'Sessions are play-based and led by what interests your child: toys, books, songs and everyday routines become chances to practise understanding and expressing. The therapist shows you what they are working on and suggests simple ideas to try at home between visits.',
    faqs: [
      'Where can I find speech therapy near me in Gurgaon? | Moonlight Neurocare offers speech therapy for children at our centre in Sector 37C, Gurugram, close to Sectors 37D, 10A, 10, 9 and the Dwarka Expressway. Book an assessment and we will plan sessions at a time that suits your family.',
      'When should we ask about speech therapy? | Whenever you have a question about how your child understands or uses language. You do not need a referral; an assessment helps decide whether support would be useful now.',
      'Does speech therapy only help with talking? | No. It also covers understanding language, social communication, and other ways to communicate such as gestures, pictures and AAC.',
      'How involved are parents? | Very. You see what the therapist is doing, and you get practical ideas to use in daily routines, which is where most practice happens.',
    ],
  },
  'occupational-therapy': {
    asks: [
      'Dressing, eating, brushing teeth or other routines that are hard to manage',
      'Handwriting, cutting or other fine-motor tasks at school',
      'Strong reactions to noise, touch, clothes or textures',
      'Clumsiness, low energy or difficulty sitting for activities',
      'Difficulty joining play with other children',
    ],
    session:
      'An occupational therapist uses play, movement and everyday tasks to work on the skills your child needs at home and school. Our sensory gym, swings and fine-motor activities make practice feel like play, and the therapist suggests small changes to routines and spaces that make daily life easier.',
    faqs: [
      'Where can I find occupational therapy near me in Gurgaon? | Moonlight Neurocare offers occupational therapy for children, with a sensory gym, at our centre in Sector 37C, Gurugram, close to Sectors 37D, 10A, 10, 9 and the Dwarka Expressway. Book an assessment to get started.',
      'What does an occupational therapist do for children? | They help children take part in everyday activities — self-care, play, learning and school tasks — by building skills and adapting tasks or environments.',
      'Is occupational therapy the same as sensory integration therapy? | Sensory integration is one approach some occupational therapists use. The therapist will explain which approaches suit your child after the assessment.',
      'Can occupational therapy help with handwriting? | Yes, handwriting and other fine-motor school tasks are common reasons families come to an occupational therapist.',
    ],
  },
  'aba-therapy': {
    asks: [
      'Ways to help your child communicate wants and needs',
      'Building everyday skills such as routines, waiting or self-care',
      'Understanding what makes certain situations hard for your child',
      'Structured learning that fits your child’s interests',
      'Support that works alongside speech and occupational therapy',
    ],
    session:
      'Sessions are planned around your child’s interests, comfort and goals your family agrees with. The therapist breaks skills into small steps, uses what motivates your child, and tracks progress so you can see what is working. Your child’s wellbeing and preferences come first.',
    faqs: [
      'Is ABA right for every autistic child? | Not necessarily. Suitability is decided with your family after an individual assessment, and the approach is adapted to your child’s comfort and autonomy.',
      'What do goals look like? | Goals are practical and agreed with you — for example asking for help, joining a routine, or learning a new everyday skill.',
      'Can ABA be combined with other therapies? | Yes. Many children also see a speech or occupational therapist, and the team shares goals so support is consistent.',
    ],
  },
  'sensory-integration-therapy': {
    asks: [
      'Covering ears, avoiding crowds or becoming upset in noisy places',
      'Seeking constant movement, jumping or crashing into things',
      'Avoiding certain foods, clothes, haircuts or messy play',
      'Difficulty calming down after excitement or change',
      'Finding it hard to focus in a busy classroom',
    ],
    session:
      'Sessions take place in our sensory gym with swings, trampolines, climbing and tactile activities. The therapist watches how your child responds, adjusts the activities so they feel safe and enjoyable, and helps you find calming or alerting strategies to use at home and school.',
    faqs: [
      'What are sensory processing differences? | They are differences in how a child notices and responds to sound, touch, movement, taste or sight, which can make some everyday situations harder.',
      'Will my child just be playing? | It looks like play on purpose: each activity is chosen to help your child feel organised and comfortable, and the therapist adjusts it as they go.',
      'What can we do at home? | The therapist suggests simple activities and changes to routines or spaces that help your child stay calm and focused.',
    ],
  },
  'yoga-therapy': {
    asks: [
      'Calming and relaxation routines that your child enjoys',
      'Body awareness, balance and posture',
      'Gentle movement for children who find sport overwhelming',
      'Breathing activities to use before school or bedtime',
    ],
    session:
      'Sessions use simple, adapted poses, breathing games and stories in a calm space. Activities are chosen for your child’s comfort and abilities, and any medical precautions are discussed first.',
    faqs: [
      'Is yoga therapy safe for every child? | Suitability is checked first, and poses are adapted. Please share any medical conditions or precautions before starting.',
      'Can children with autism or ADHD join? | Many families ask about this. The team discusses whether individual or small-group sessions suit your child.',
      'Do we need to bring anything? | Comfortable clothes are enough. The center provides mats and props.',
    ],
  },
  'neurodevelopmental-therapy': {
    asks: [
      'Sitting, standing, walking or balance that is developing later than expected',
      'Muscle tone, posture or coordination',
      'Moving safely and confidently in play',
      'Support alongside a doctor’s or physiotherapist’s advice',
    ],
    session:
      'After an assessment of movement and posture, the therapist works through hands-on, play-based activities to support your child’s movement and participation. You learn positions and activities to use at home, and progress is reviewed with you regularly.',
    faqs: [
      'Who is neurodevelopmental therapy for? | Children with movement or coordination needs, including some with cerebral palsy or developmental delay. An assessment decides whether it suits your child.',
      'Do we need a doctor’s referral? | Not to ask questions. Please bring any reports you have; the team may suggest checking with your child’s doctor.',
      'Will you show us exercises for home? | Yes. Home practice is a key part, and the therapist keeps it simple and realistic.',
    ],
  },
  'remedial-therapy': {
    asks: [
      'Reading, spelling or writing that is harder than expected',
      'Number work and maths concepts',
      'Attention and organisation for schoolwork',
      'Confidence and motivation around learning',
      'Support alongside school or a home tutor',
    ],
    session:
      'A special educator works one-to-one with your child using structured, multi-sensory methods matched to how your child learns best. Sessions build on strengths, break tasks into steps, and keep in touch with what is happening at school.',
    faqs: [
      'What is remedial teaching? | Individual teaching that fills gaps in reading, writing or maths and teaches strategies that suit the way your child learns.',
      'Is this the same as tuition? | No. Tuition usually follows the school syllabus; remedial teaching works on the underlying skills and learning strategies.',
      'Can sessions happen at home? | Yes — see our home tutor service for a special educator who visits your home in Gurugram.',
    ],
  },
  'music-play-therapy': {
    asks: [
      'Expressing feelings through play rather than words',
      'Taking turns and sharing attention with others',
      'Confidence in new or social situations',
      'Joyful activities that motivate communication',
    ],
    session:
      'Sessions use instruments, songs, rhythm and child-led play to create chances for connection and expression. The therapist follows your child’s lead, builds on what they enjoy, and shares ideas you can use at home.',
    faqs: [
      'Does my child need musical skills? | No. The focus is on connection and expression, not on learning an instrument.',
      'Is it individual or in a group? | Both formats may be offered; the team suggests what suits your child.',
      'How does play help? | Play is how children naturally communicate and explore, so it is a comfortable way to build new skills.',
    ],
  },
};

// "Question | Answer" lines → [{ q, a }].
export const parseFaqLines = (lines) =>
  (lines || [])
    .map((line) => String(line).split('|'))
    .filter((parts) => parts.length >= 2 && parts[0].trim() && parts.slice(1).join('|').trim())
    .map((parts) => ({ q: parts[0].trim(), a: parts.slice(1).join('|').trim() }));
