import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

const schema = z.object({
  brand_name: z.string().min(2),
  product_name: z.string().min(2),
  campaign_goal: z.string().min(4),
  budget: z.coerce.number().min(1000),
  platforms: z.string().min(2),
  target_niches: z.string().min(2),
  geographies: z.string().optional(),
  tone: z.string().min(3),
  deliverables: z.string().min(3),
  campaign_window: z.string().min(3)
});

type FormValues = z.infer<typeof schema>;

export function CampaignForm({ onSubmit }: { onSubmit: (payload: Record<string, unknown>) => Promise<void> }) {
  const {
    register,
    handleSubmit,
    formState: { errors }
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      brand_name: "Patagonia",
      product_name: "Fall Activewear",
      campaign_goal: "Awareness and affiliate sales",
      budget: 20000,
      platforms: "TikTok, Instagram",
      target_niches: "fitness, outdoor",
      geographies: "US, Canada",
      tone: "authentic, eco-conscious, outdoor-focused",
      deliverables: "short videos, story frames, lifestyle product mentions",
      campaign_window: "4 weeks"
    }
  });

  const submit = (values: FormValues) =>
    onSubmit({
      ...values,
      platforms: values.platforms.split(",").map((item) => item.trim()),
      target_niches: values.target_niches.split(",").map((item) => item.trim()),
      geographies: values.geographies?.split(",").map((item) => item.trim()).filter(Boolean) ?? []
    });

  return (
    <section className="panel panel-form">
      <div className="panel-header">
        <p className="section-kicker">Campaign brief</p>
        <h2>Generate a creator campaign package</h2>
      </div>
      <form className="brief-form" onSubmit={handleSubmit(submit)}>
        <label>
          <span>Brand</span>
          <input {...register("brand_name")} />
          {errors.brand_name ? <small>{errors.brand_name.message}</small> : null}
        </label>
        <label>
          <span>Product</span>
          <input {...register("product_name")} />
        </label>
        <label className="full">
          <span>Campaign goal</span>
          <textarea rows={3} {...register("campaign_goal")} />
        </label>
        <label>
          <span>Budget</span>
          <input type="number" {...register("budget")} />
        </label>
        <label>
          <span>Platforms</span>
          <input {...register("platforms")} />
        </label>
        <label>
          <span>Target niches</span>
          <input {...register("target_niches")} />
        </label>
        <label>
          <span>Geographies</span>
          <input {...register("geographies")} />
        </label>
        <label className="full">
          <span>Tone</span>
          <textarea rows={2} {...register("tone")} />
        </label>
        <label className="full">
          <span>Deliverables</span>
          <textarea rows={2} {...register("deliverables")} />
        </label>
        <label>
          <span>Campaign window</span>
          <input {...register("campaign_window")} />
        </label>
        <button className="primary-button" type="submit">
          Generate Campaign
        </button>
      </form>
    </section>
  );
}

