
const activities = [
  {
    title: "New shelter request submitted",
    detail: "Shelter North · 50 blankets",
    time: "10 minutes ago",
    status: "Urgent",
  },
  {
    title: "Inventory received",
    detail: "Centre Central · 120 winter jackets",
    time: "35 minutes ago",
    status: "Received",
  },
  {
    title: "Volunteer claimed an allocation",
    detail: "Allocation #WC-1042",
    time: "1 hour ago",
    status: "Claimed",
  },
  {
    title: "Delivery receipt confirmed",
    detail: "Shelter East · 30 blankets",
    time: "2 hours ago",
    status: "Delivered",
  },
];

export default function RecentActivity() {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-[#172B4D]">Recent Activity</h3>
          <p className="mt-1 text-xs text-slate-500">
            Latest updates across the relief network
          </p>
        </div>
        <button className="text-sm font-medium text-[#C66B2B]">
          View all
        </button>
      </div>

      <div className="divide-y divide-slate-100">
        {activities.map((activity, index) => (
          <div
            key={index}
            className="flex flex-col justify-between gap-2 py-4 sm:flex-row sm:items-center"
          >
            <div>
              <p className="text-sm font-medium text-slate-800">
                {activity.title}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {activity.detail}
              </p>
            </div>

            <div className="flex items-center gap-3">
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-600">
                {activity.status}
              </span>
              <span className="text-xs text-slate-400">{activity.time}</span>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
