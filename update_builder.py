import re

with open('prk-agrichain/src/pages/ContractBuilder.tsx', 'r', encoding='utf-8') as f:
    text = f.read()

new_coop = '''      {/* Cooperative */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="rounded-storybook border-2 border-foreground bg-secondary/30 shadow-sticker p-6"
      >
        <div className="flex items-center gap-3 mb-2">
          <Users className="w-6 h-6" />
          <h2 className="font-handwriting text-2xl font-bold">Join Your Local Assembly Block! 🤝</h2>
        </div>
        <p className="text-muted-foreground mb-3">
          {coopData ? \\ farmers in \ — total \ kg pooled together for better bargaining power!\ : "Loading local assemblies..."}
        </p>
        <div className="flex flex-wrap gap-2">
          {coopData && coopData.members.slice(0, 5).map((n: string, i: number) => (
            <span key={i} className="px-3 py-1 rounded-full border-2 border-foreground/30 bg-card text-sm font-semibold">
              🧑‍🌾 {n}
            </span>
          ))}
          {coopData && coopData.members.length > 5 && (
            <span className="px-3 py-1 rounded-full border-2 border-foreground/30 bg-card text-sm font-semibold">
              +{coopData.members.length - 5} more
            </span>
          )}
        </div>
      </motion.div>

      {/* CTA */}'''

match = re.search(r'      \{\/\* Cooperative \*\/}.*?\{\/\* CTA \*\/}', text, flags=re.DOTALL)
if match:
    text = text.replace(match.group(0), new_coop)
    with open('prk-agrichain/src/pages/ContractBuilder.tsx', 'w', encoding='utf-8') as f:
        f.write(text)
    print("UI Upate Success")
