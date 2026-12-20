
import Link from "next/link";
import {
  ShieldCheck,
  HeartHandshake,
  MapPin,
  Package,
  Truck,
  Users,
  ArrowRight,
  CheckCircle2,
  Snowflake,
  HandHeart,
  Building2,
  ClipboardList,
} from "lucide-react";

export default function HomePage() {
  return (
    <main className="min-h-screen bg-[#F5F3EE] text-[#172B4D]">
      {/* Navbar */}
      <header className="sticky top-0 z-50 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 md:px-8">
          <Link href="/" className="flex items-center gap-3">
            <div className="rounded-xl bg-[#172B4D] p-2.5 text-white">
              <ShieldCheck size={25} />
            </div>

            <div>
              <h1 className="text-xl font-bold tracking-tight">
                WarmConnect
              </h1>
              <p className="text-xs text-slate-500">
                Need-first winter relief network
              </p>
            </div>
          </Link>

          <nav className="hidden items-center gap-8 text-sm font-medium text-slate-600 md:flex">
            <a href="#about" className="hover:text-[#E98B45]">
              About
            </a>
            <a href="#how-it-works" className="hover:text-[#E98B45]">
              How It Works
            </a>
            <a href="#roles" className="hover:text-[#E98B45]">
              Who Can Join
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="rounded-lg px-4 py-2.5 text-sm font-semibold hover:bg-slate-100"
            >
              Login
            </Link>

            <Link
              href="/register"
              className="rounded-lg bg-[#E98B45] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#d77932]"
            >
              Sign Up
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-[#172B4D]">
        <div className="absolute -right-32 -top-32 h-96 w-96 rounded-full bg-[#E98B45]/10 blur-3xl" />
        <div className="absolute -bottom-40 -left-20 h-96 w-96 rounded-full bg-blue-400/10 blur-3xl" />

        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-5 py-20 md:px-8 md:py-28 lg:grid-cols-2">
          <div>
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-4 py-2 text-sm text-orange-200">
              <Snowflake size={16} />
              Winter Relief. Connected.
            </div>

            <h1 className="text-4xl font-extrabold leading-tight text-white md:text-6xl">
              No one should face
              <span className="block text-[#E98B45]">
                winter alone.
              </span>
            </h1>

            <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300">
              WarmConnect connects people facing winter hardship with
              shelters, collection centres, volunteers and essential
              resources — making sure help reaches those who need it most.
            </p>

            <div className="mt-9 flex flex-col gap-4 sm:flex-row">
              <Link
                href="/register"
                className="flex items-center justify-center gap-2 rounded-xl bg-[#E98B45] px-7 py-4 font-semibold text-white transition hover:bg-[#d77932]"
              >
                Join WarmConnect
                <ArrowRight size={19} />
              </Link>

              <Link
                href="/login"
                className="flex items-center justify-center gap-2 rounded-xl border border-white/25 px-7 py-4 font-semibold text-white transition hover:bg-white/10"
              >
                Sign In
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap gap-5 text-sm text-slate-300">
              <span className="flex items-center gap-2">
                <CheckCircle2 size={17} className="text-green-400" />
                Need-first assistance
              </span>
              <span className="flex items-center gap-2">
                <CheckCircle2 size={17} className="text-green-400" />
                Coordinated delivery
              </span>
            </div>
          </div>

          {/* Hero Visual */}
          <div className="relative">
            <div className="rounded-3xl border border-white/10 bg-white/5 p-5 shadow-2xl backdrop-blur md:p-8">
              <div className="rounded-2xl bg-white p-6 md:p-8">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-slate-500">
                      Winter Relief Network
                    </p>
                    <h2 className="mt-1 text-xl font-bold">
                      Help in Motion
                    </h2>
                  </div>

                  <div className="rounded-xl bg-orange-50 p-3 text-[#E98B45]">
                    <HeartHandshake size={28} />
                  </div>
                </div>

                <div className="mt-7 space-y-4">
                  <div className="flex items-center gap-4 rounded-xl bg-slate-50 p-4">
                    <div className="rounded-lg bg-blue-100 p-3 text-blue-700">
                      <ClipboardList size={22} />
                    </div>
                    <div>
                      <p className="font-semibold">A need is reported</p>
                      <p className="text-sm text-slate-500">
                        A community member identifies a shortage.
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center justify-center">
                    <ArrowRight className="rotate-90 text-[#E98B45]" />
                  </div>

                  <div className="flex items-center gap-4 rounded-xl bg-slate-50 p-4">
                    <div className="rounded-lg bg-orange-100 p-3 text-orange-700">
                      <Package size={22} />
                    </div>
                    <div>
                      <p className="font-semibold">Resources are matched</p>
                      <p className="text-sm text-slate-500">
                        Available stock is allocated to real needs.
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center justify-center">
                    <ArrowRight className="rotate-90 text-[#E98B45]" />
                  </div>

                  <div className="flex items-center gap-4 rounded-xl bg-green-50 p-4">
                    <div className="rounded-lg bg-green-100 p-3 text-green-700">
                      <Truck size={22} />
                    </div>
                    <div>
                      <p className="font-semibold">Relief reaches people</p>
                      <p className="text-sm text-slate-500">
                        Volunteers deliver and confirm receipt.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="mt-6 rounded-xl bg-[#172B4D] p-4 text-center text-sm font-medium text-white">
                  From need to delivery — one connected network.
                </div>
              </div>
            </div>

            <div className="absolute -bottom-5 -left-5 hidden items-center gap-3 rounded-xl bg-white p-4 shadow-lg sm:flex">
              <div className="rounded-lg bg-green-50 p-2 text-green-600">
                <HandHeart size={22} />
              </div>
              <div>
                <p className="text-sm font-bold">Every contribution matters</p>
                <p className="text-xs text-slate-500">
                  Together, we can make a difference.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* About */}
      <section id="about" className="mx-auto max-w-7xl px-5 py-20 md:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <p className="text-sm font-bold uppercase tracking-widest text-[#E98B45]">
            About WarmConnect
          </p>

          <h2 className="mt-4 text-3xl font-bold md:text-4xl">
            Turning scattered resources into coordinated relief
          </h2>

          <p className="mt-5 leading-7 text-slate-600">
            During winter, people need blankets, warm clothes and shelter.
            Resources may exist across collection centres, but connecting
            them to the right needs can be difficult. WarmConnect brings
            these efforts together through one coordinated platform.
          </p>
        </div>

        <div className="mt-12 grid gap-6 md:grid-cols-3">
          <FeatureCard
            icon={<MapPin size={25} />}
            title="Need-First Approach"
            description="Prioritize verified shortages and urgent winter relief needs instead of distributing resources blindly."
          />

          <FeatureCard
            icon={<Package size={25} />}
            title="Smart Resource Matching"
            description="Connect shelter requirements with suitable available stock across collection centres."
          />

          <FeatureCard
            icon={<Truck size={25} />}
            title="Accountable Deliveries"
            description="Coordinate volunteers, track delivery progress and confirm that resources reach their destination."
          />
        </div>
      </section>

      {/* How it Works */}
      <section id="how-it-works" className="bg-white py-20">
        <div className="mx-auto max-w-7xl px-5 md:px-8">
          <div className="text-center">
            <p className="text-sm font-bold uppercase tracking-widest text-[#E98B45]">
              The Process
            </p>
            <h2 className="mt-4 text-3xl font-bold md:text-4xl">
              From need to delivery
            </h2>
            <p className="mx-auto mt-4 max-w-2xl text-slate-600">
              A transparent workflow that connects every step of winter relief.
            </p>
          </div>

          <div className="mt-14 grid gap-8 md:grid-cols-4">
            <ProcessCard
              number="01"
              title="Identify a Need"
              description="Report a shortage or submit a shelter resource request."
            />

            <ProcessCard
              number="02"
              title="Match Resources"
              description="Find suitable inventory and reserve resources for the request."
            />

            <ProcessCard
              number="03"
              title="Coordinate Delivery"
              description="Volunteers claim tasks, collect resources and deliver them."
            />

            <ProcessCard
              number="04"
              title="Confirm Receipt"
              description="Shelters confirm delivered quantities and close fulfilled needs."
            />
          </div>
        </div>
      </section>

      {/* Roles */}
      <section id="roles" className="mx-auto max-w-7xl px-5 py-20 md:px-8">
        <div className="text-center">
          <p className="text-sm font-bold uppercase tracking-widest text-[#E98B45]">
            Get Involved
          </p>

          <h2 className="mt-4 text-3xl font-bold md:text-4xl">
            One platform. Many ways to help.
          </h2>

          <p className="mx-auto mt-4 max-w-2xl text-slate-600">
            Join WarmConnect through the role that best describes your
            contribution to winter relief.
          </p>
        </div>

        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <RoleCard
            icon={<Users size={25} />}
            title="Reporter"
            description="Identify and report winter relief needs in your community."
          />

          <RoleCard
            icon={<Building2 size={25} />}
            title="Shelter"
            description="Manage shortages, request resources and confirm deliveries."
          />

          <RoleCard
            icon={<Package size={25} />}
            title="Collection Centre"
            description="Manage available stock and coordinate allocations."
          />

          <RoleCard
            icon={<Truck size={25} />}
            title="Volunteer"
            description="Claim delivery tasks and help resources reach shelters."
          />
        </div>

        <div className="mt-12 rounded-2xl bg-[#172B4D] px-6 py-12 text-center text-white md:px-12">
          <h2 className="text-3xl font-bold">
            Be part of a warmer tomorrow.
          </h2>

          <p className="mx-auto mt-4 max-w-2xl text-slate-300">
            Join the network that connects needs, resources and people
            working together to make winter safer.
          </p>

          <Link
            href="/register"
            className="mt-8 inline-flex items-center gap-2 rounded-xl bg-[#E98B45] px-7 py-4 font-semibold text-white hover:bg-[#d77932]"
          >
            Create Your Account
            <ArrowRight size={19} />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col justify-between gap-5 px-5 py-8 md:flex-row md:items-center md:px-8">
          <div className="flex items-center gap-3">
            <ShieldCheck className="text-[#E98B45]" size={24} />
            <div>
              <p className="font-bold">WarmConnect</p>
              <p className="text-xs text-slate-500">
                Need-first winter relief network
              </p>
            </div>
          </div>

          <p className="text-sm text-slate-500">
            Connecting needs with resources. Delivering warmth with care.
          </p>

          <div className="flex gap-5 text-sm font-medium">
            <Link href="/login" className="hover:text-[#E98B45]">
              Login
            </Link>
            <Link
  href="/register"
  className="rounded-lg bg-[#E98B45] px-5 py-3 font-semibold text-white transition hover:bg-[#d77932]"
>
  Sign Up
</Link>
          </div>
        </div>
      </footer>
    </main>
  );
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm transition hover:-translate-y-1 hover:shadow-md">
      <div className="mb-5 inline-flex rounded-xl bg-orange-50 p-3 text-[#E98B45]">
        {icon}
      </div>

      <h3 className="text-lg font-bold">{title}</h3>
      <p className="mt-3 text-sm leading-6 text-slate-600">{description}</p>
    </div>
  );
}

function ProcessCard({
  number,
  title,
  description,
}: {
  number: string;
  title: string;
  description: string;
}) {
  return (
    <div className="relative rounded-xl border border-slate-200 bg-[#F5F3EE] p-6">
      <span className="text-3xl font-extrabold text-[#E98B45]">{number}</span>
      <h3 className="mt-5 font-bold">{title}</h3>
      <p className="mt-3 text-sm leading-6 text-slate-600">{description}</p>
    </div>
  );
}

function RoleCard({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 transition hover:border-[#E98B45] hover:shadow-md">
      <div className="mb-4 inline-flex rounded-lg bg-[#172B4D] p-3 text-white">
        {icon}
      </div>

      <h3 className="font-bold">{title}</h3>
      <p className="mt-3 text-sm leading-6 text-slate-600">{description}</p>
    </div>
  );
}
