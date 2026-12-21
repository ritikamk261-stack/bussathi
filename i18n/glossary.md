# BusSathi translation glossary

Use these fixed terms consistently in UI, assistant replies, and reviewed translations.

| Concept | English | Kannada | Hindi |
| --- | --- | --- | --- |
| Stop | Stop | ನಿಲ್ದಾಣ | स्टॉप |
| Route | Route | ಮಾರ್ಗ | रूट |
| Fare | Fare | ಪ್ರಯಾಣ ದರ | किराया |
| Transfer | Transfer | ಬದಲಾವಣೆ | बदलाव |
| Delay | Delay | ವಿಳಂಬ | देरी |

## Translation rules

- Preserve the distinctions between **Scheduled**, **Estimated**, and **Live**. Never call sample timetable or crowd estimates live.
- Keep full-sentence placeholders intact, including `{minutes}`, `{stop}`, `{route}`, and `{accuracy}`.
- Localize complete sentences rather than translating fragments out of context.
- Locale JSON files translated by machine must keep `"reviewed": false` until a fluent reviewer approves them.
