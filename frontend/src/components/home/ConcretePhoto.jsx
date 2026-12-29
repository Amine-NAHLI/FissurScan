const DEMO_PHOTO = "/home/concrete-crack-photo.webp";

export default function ConcretePhoto({ src, alt }) {
  return (
    <img
      src={src || DEMO_PHOTO}
      alt={alt}
      width={1200}
      height={900}
      className="h-full w-full object-cover"
    />
  );
}
